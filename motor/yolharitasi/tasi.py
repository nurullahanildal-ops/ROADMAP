"""Taşıma çekirdeği (F-0063, MOT-DZN-1a): madde ya da dalı kaynaktan keser, hedef alanda yeni kimlikle yazar.

Kaynakta her taşınan maddenin yerinde yönlendirme satırı kalır: `[-]` ve `tasindi:: <proje>:<yeni kod>` (K-0289). Eski
kimlik çözülmeye devam eder, numarası yeniden kullanılmaz. Haritadaki bağlar (`dependsOn`, `bulundu::`, `kaynak::`, ön
bilgideki madde alanları, blok ref'ler) yeni kimliklere yazılır (MOT-DZN-1b). Taşıma `tasi` olayı yazar; sonunda
`yh dogrula` taşımadan öncekinden çok hata verirse bütün notlar eski haline döner.

Projeler arası taşıma (MOT-DZN-2a): `--hedef <proje>:ALAN` yalnız `[[motor]]` listesindeki, yh kurulu projenin harita
kasasına o projenin ayarıyla yazar (K-0283); iki haritada da `dogrula` denetlenir. `--bagli kir` (varsayılan): proje
sınırını aşan giden bağlar `ikinci:<kaynak-proje>:<kod>` biçimine dönüşür, kaynak haritadaki gelen bağlar
`ikinci:<hedef-proje>:<kod>` olur; taşınan kökün altına `geldigi::` eklenir (MOT-DZN-2b). `--bagli birlikte`: sınırı
aşan bağ varsa ret. Taşınan maddenin fikir / sorun / karar notu bağı (`kaynak:: [[F-…]]`) kaynak kasada kalır; hedefte
`ikinci:<kaynak-proje>:F-0001` düz değeri olur (MOT-DZN-8). Dış belge bağı (`kaynak:: [[belge#bölüm]]`) değişmez.
"""

from __future__ import annotations

import contextlib
import re
from dataclasses import dataclass, replace
from pathlib import Path

from . import adlandir, islem, olay, proje
from .ayar import Ayar, yukle
from .bicim import (
    ALAN_SATIRI_RE,
    BAGIMLI_RE,
    BLOK_RE,
    GOREV_RE,
    KIMLIK_RE,
    Madde,
    Not,
    girinti_olc,
    kutu_degistir,
    link_adi,
    metin_oku,
    not_yaz,
    on_bilgi,
)
from .dogrula import dogrula
from .harita import Harita
from .hata import YhHata

_NUMARA = re.compile(r"\*\*[0-9][0-9a-z-]*\*\*\s*")
_BLOK_REF = re.compile(r"\[\[(?P<not>[^\]\[|#]*)#\^(?P<id>[A-Za-z0-9-]+)(?P<takma>\|[^\]\[]*)?\]\]")
_BAG_SATIRI = re.compile(r"^(?P<bas>[ \t]*[-*] (?:bulundu|kaynak):: *)(?P<deger>[A-Za-z0-9-]+)(?P<son>\s*)$")
_NOT_BAGI = re.compile(r"^(?P<bas>[ \t]*[-*] (?P<ad>sorun|karar|kaynak):: *)(?P<deger>\[\[.*\]\])(?P<son>\s*)$")
_YH_NOT = re.compile(r"^[FKS]-\d{4}")
_ON_BAG = re.compile(r"^(?P<bas>(?:madde|cozum|dugum|bulundu|kaynak): *)(?P<deger>[A-Za-z0-9-]+)(?P<son>\s*)$")


@dataclass
class Tasima:
    eslesme: dict[str, str]  # eski kimlik -> yeni kimlik
    satirlar: list[str]  # insan için: ne oldu / ne olacak
    hedef: Not  # dalın yazıldığı not (dolu alanda devam notu)


def yonlendirme_mi(m: Madde) -> bool:
    """Taşınmış maddenin kaynakta kalan satırı. `tasindi::` değerinde `:` yoksa eski alan işaretidir (`yh yeniden`)."""
    return m.kutu == "-" and ":" in (m.deger("tasindi") or "")


@dataclass
class _Hedef:
    ayar: Ayar  # hedef projenin ayarı (aynı projede: kaynağınki)
    alan: str
    proje: str  # `tasindi::` içindeki proje adı
    dis: bool  # başka projeye


def _hedef_coz(ayar: Ayar, hedef: str) -> _Hedef:
    ad, ayrac, alan = hedef.strip().rpartition(":")
    if not alan.strip() or (ayrac and not ad.strip()):
        raise YhHata("--hedef [proje:]ALAN gerekli")
    m = proje.hedef_motor(ayar, ad) if ayrac else None
    if m is None:
        return _Hedef(ayar, alan.strip(), ayar.ad, False)
    if ayar.salt_okuma:
        raise YhHata("salt okunur ayar: başka projeye taşınmaz")
    try:
        hedef_ayar = yukle(m.kok)
    except (OSError, ValueError) as e:
        raise YhHata(f"hedef proje {m.ad}: ayar okunamadı: {e}") from e
    return _Hedef(hedef_ayar, alan.strip(), m.ad, True)


def _sinir_denetle(h: Harita, dal: list[Madde], bagli: str = "birlikte") -> set[str]:
    """Proje sınırını aşan bağları toplar; bagli='birlikte' ise hata fırlatır, 'kir' ise dış id kümesi döner."""
    icerde = {m.id for m in dal}
    cikis: dict[str, list[str]] = {}
    giris_asan: list[str] = []
    for m in dal:
        diger = [d for d in m.bagimli if d not in icerde]
        for j in _kendi_satirlari(m)[1:]:
            s = m.alan.satirlar[j]
            anilan = [r["id"] for r in _BLOK_REF.finditer(s)]
            if b := _BAG_SATIRI.match(s):
                anilan.append(b["deger"])
            diger.extend(x.lower() for x in anilan if x.lower() in h.maddeler and x.lower() not in icerde)
        diger.extend(r["id"].lower() for r in _BLOK_REF.finditer(m.baslik) if r["id"].lower() not in icerde)
        if diger:
            cikis[m.id] = diger
    for m in h.maddeler.values():
        if m.id not in icerde and not yonlendirme_mi(m):
            giris_asan.extend(f"{m.kod} -> {d}" for d in m.bagimli if d in icerde)
    if bagli == "birlikte":
        asan: list[str] = []
        for m in dal:
            asan.extend(f"{m.kod} -> {d}" for d in cikis.get(m.id, []))
        asan.extend(giris_asan)
        if asan:
            raise YhHata(f"proje sınırını aşan bağ var, taşınmadı (MOT-DZN-2b): {', '.join(asan[:5])}")
    return {d for ds in cikis.values() for d in ds}


def _not_bagi(s: str, proje: str) -> str | None:
    """Kaynak kasadaki nota giden bağ satırının hedef projedeki hali; çevrilecek bağ yoksa None."""
    b = _NOT_BAGI.match(s)
    if b is None:
        return None
    ad = link_adi(b["deger"])
    kod = _YH_NOT.match(ad)
    if kod is None and b["ad"] == "kaynak":
        return None  # dış belge bağı
    return f"{b['bas']}ikinci:{proje}:{kod[0] if kod else ad}{b['son']}"


def _dal(m: Madde) -> list[Madde]:
    """Madde ve altı (devam notundakiler dahil), ağaç sırasıyla. Daha önce taşınmış alt maddeler yerinde kalır."""
    sonuc = [m]
    for c in m.cocuklar:
        if not yonlendirme_mi(c):
            sonuc.extend(_dal(c))
    return sonuc


def _denetle(dal: list[Madde]) -> None:
    for m in dal:
        if not m.id_satirda:
            raise YhHata(f"`[id:: …]` olmayan madde taşınamaz: {m.baslik[:40]} (yh dogrula)")
        if m.kutu == "/":
            raise YhHata(f"{m.kod} yapılıyor [/]: önce bitir ya da bırak")


def _yeni_kimlikler(ayar: Ayar, h: Harita, hedef: Not, dal: list[Madde]) -> dict[str, Madde]:
    """Eski kimlik -> yeni numarasını ve kimliğini taşıyan kopya. Kök hedefte kök olur; alt numaralar sırayla verilir."""
    kullanilmis = islem.kullanilmis_kimlikler(ayar, h)
    onek = hedef.kod.lower() + "-"
    kok = dal[0]
    numara = islem.sonraki_numara(hedef, None, kullanilmis)
    yeni = {kok.id: replace(kok, id=onek + numara, numara=numara)}
    kullanilmis.add(onek + numara)
    sayac: dict[str, int] = {}
    for m in dal[1:]:
        assert m.ust is not None
        ust = yeni[m.ust.id]
        sira = sayac.get(ust.id, 0)
        while True:
            sira += 1
            numara = islem._numara(ust, sira)
            if onek + numara not in kullanilmis:
                break
        sayac[ust.id] = sira
        yeni[m.id] = replace(m, id=onek + numara, numara=numara)
        kullanilmis.add(onek + numara)
    return yeni


def _kendi_satirlari(m: Madde) -> list[int]:
    """Maddenin kendi notundaki satır numaraları; aynı nottaki alt maddelerin blokları hariç."""
    disarida: set[int] = set()
    for c in m.cocuklar:
        if c.alan is m.alan:
            disarida.update(range(c.satir, c.son_satir + 1))
    return [i for i in range(m.satir, m.son_satir + 1) if i not in disarida]


def _baslik_satiri(m: Madde, yeni: Madde, girinti: str, eslesme: dict[str, str]) -> str:
    g = GOREV_RE.match(m.alan.satirlar[m.satir])
    assert g is not None
    metin = g["metin"]
    numara = f"**{yeni.numara}** "
    metin = _NUMARA.sub(numara, metin, count=1) if m.numara else numara + metin
    metin = KIMLIK_RE.sub(f"[id:: {yeni.id}]", metin, count=1)
    bag = ", ".join(eslesme.get(d, d) for d in m.bagimli)
    metin = BAGIMLI_RE.sub(lambda _: f"[dependsOn:: {bag}]", metin, count=1)
    metin = BLOK_RE.sub("", " " + metin).strip()
    return f"{girinti}- [{m.kutu}] {metin} ^{yeni.id}"


def _hedef_blogu(
    dal: list[Madde],
    yeni: dict[str, Madde],
    eslesme_ext: dict[str, str] | None = None,
    geldigi: str | None = None,
) -> list[str]:
    eslesme = {eski: y.id for eski, y in yeni.items()}
    if eslesme_ext:
        eslesme = {**eslesme, **eslesme_ext}
    birim = "\t" if "\t" in "".join(m.girinti_ham for m in dal) else "  "
    derinlik: dict[str, int] = {}
    satirlar: list[str] = []
    for i, m in enumerate(dal):
        assert i == 0 or m.ust is not None
        derinlik[m.id] = 0 if i == 0 or m.ust is None else derinlik[m.ust.id] + 1
        girinti = birim * derinlik[m.id]
        satirlar.append(_baslik_satiri(m, yeni[m.id], girinti, eslesme))
        if i == 0 and geldigi:
            satirlar.append(f"{girinti}{birim}- geldigi:: {geldigi}")
        for j in _kendi_satirlari(m)[1:]:
            s = m.alan.satirlar[j]
            a = ALAN_SATIRI_RE.match(s)
            if a and a["ad"].lower() in ("ust", "tasindi"):
                continue  # yeni yerde üst bağı girintidir; eski alan işareti yeni kimlikte gereksiz
            if not s.strip():
                continue
            fazla = max(girinti_olc(s[: len(s) - len(s.lstrip())]) - m.girinti, 0)
            alt = birim if birim == "\t" and fazla else " " * fazla
            satirlar.append(girinti + alt + s.lstrip())
    return satirlar


def _devam_adi(h: Harita, kaynak: Not, gerek: int) -> Not:
    """`islem._devam_notu`nun seçeceği not, hiçbir şey yazmadan (`--sim` gerçekle aynı notu söylesin)."""
    kardes = [x for x in h.notlar if x.kod.lower() == kaynak.kod.lower() and x.yol.parent == kaynak.yol.parent]
    for x in kardes:
        if x is not kaynak and islem._bayt(x.satirlar) + gerek <= islem.DEVAM_SINIRI:
            return x
    hat = adlandir.ayir(kaynak.yol.stem)[0]
    amac = adlandir.amac_oku(kaynak.satirlar) or next(
        (adlandir.amac_oku(x.satirlar) for x in kardes if adlandir.amac_oku(x.satirlar)), ""
    )
    sira = 2
    while any(adlandir.ayir(p.stem)[:2] == (hat, sira) for p in kaynak.yol.parent.glob("*.md")):
        sira += 1
    return replace(kaynak, yol=kaynak.yol.parent / f"{adlandir.alan_adi(hat, sira, amac)}.md")


def _kaynak_baglarini_guncelle(ayar: Ayar, ikinci: dict[str, str], yaz: bool) -> list[str]:
    """Kaynak haritada taşınan maddelere gelen dependsOn/bulundu/kaynak bağlarını ikinci: biçimine çevirir."""
    degisen: list[str] = []
    for yol in _harita_notlari(ayar):
        satirlar = metin_oku(yol)[0]
        govde = on_bilgi(satirlar)[1]
        yeni_satirlar = list(satirlar)
        for i, s in enumerate(satirlar):
            if GOREV_RE.match(s):
                mb = BAGIMLI_RE.search(s)
                if mb is not None:
                    ids = [x.strip() for x in mb["deger"].split(",") if x.strip()]
                    if any(x.lower() in ikinci for x in ids):
                        yeni_bag = ", ".join(ikinci.get(x.lower(), x) for x in ids)
                        yeni_satirlar[i] = s[: mb.start()] + f"[dependsOn:: {yeni_bag}]" + s[mb.end() :]
            elif (b := ((_ON_BAG if i < govde else _BAG_SATIRI).match(s))) and b["deger"].lower() in ikinci:
                yeni_satirlar[i] = b["bas"] + ikinci[b["deger"].lower()] + b["son"]
        fark = [j for j, (e, n) in enumerate(zip(satirlar, yeni_satirlar, strict=True)) if e != n]
        if not fark:
            continue
        degisen.extend(f"giris-bağ: {yol.relative_to(ayar.harita).as_posix()}:{j + 1}" for j in fark)
        if yaz:
            not_yaz(yol, yeni_satirlar)
    return degisen


def _yonlendirme_satirlari(m: Madde, proje: str, yeni_kod: str) -> list[str]:
    kopya = list(m.alan.satirlar)
    kutu_degistir(kopya, m, "-")
    bas = re.sub(r"\s*" + BAGIMLI_RE.pattern, "", kopya[m.satir])
    alt = m.girinti_ham + ("\t" if "\t" in m.girinti_ham else "  ")
    satirlar = [bas, f"{alt}- tasindi:: {proje}:{yeni_kod}"]
    if ust := m.deger("ust"):
        satirlar.append(f"{alt}- ust:: {ust}")  # devam notundaki yönlendirme satırı ağaçta kalsın
    return satirlar


def _bicimli(eski_yazim: str, yeni_id: str) -> str:
    """Eski bağ küçük harfli kimlikse yeni kimlik, değilse yeni kod (`BE-SES-6a`)."""
    if eski_yazim == eski_yazim.lower():
        return yeni_id
    alan, _, numara = yeni_id.rpartition("-")
    return f"{alan.upper()}-{numara}"


def _bag_satiri(s: str, on: bool, eslesme: dict[str, str], notlar: dict[str, str], gorev: bool = True) -> str:
    """Bir satırdaki eski kimlik bağlarını yeniye çevirir. `on`: satır ön bilgide. Düz metindeki kod anmaları kalır."""

    def kimlik(d: str) -> str:
        yeni = eslesme.get(d.lower())
        if yeni is None:
            return d
        return _bicimli(d, yeni)

    def bagimli(d: re.Match[str]) -> str:
        ids = [x.strip() for x in d["deger"].split(",") if x.strip()]
        if not any(x.lower() in eslesme for x in ids):
            return d[0]
        return f"[dependsOn:: {', '.join(kimlik(x) for x in ids)}]"

    def ref(r: re.Match[str]) -> str:
        eski = r["id"].lower()
        if eski not in eslesme:
            return r[0]
        takma = r["takma"] or ""
        if takma[1:].strip().lower() == eski:
            takma = "|" + _bicimli(takma[1:].strip(), eslesme[eski])
        return f"[[{notlar[eski]}#^{eslesme[eski]}{takma}]]"

    s = _BLOK_REF.sub(ref, s)
    if b := (_ON_BAG if on else _BAG_SATIRI).match(s):
        s = b["bas"] + kimlik(b["deger"]) + b["son"]
    if gorev and not on and GOREV_RE.match(s):
        s = BAGIMLI_RE.sub(bagimli, s)
    return s


def _harita_notlari(ayar: Ayar) -> list[Path]:
    return sorted(y for y in ayar.harita.rglob("*.md") if y.relative_to(ayar.harita).parts[0] != "_durum")


def _baglari_yaz(ayar: Ayar, eslesme: dict[str, str], notlar: dict[str, str], yaz: bool) -> list[str]:
    """Bütün haritada bağları yeniden yazar. Dönen: değişen (ya da `yaz` değilse değişecek) satırlar."""
    degisen: list[str] = []
    for yol in _harita_notlari(ayar):
        satirlar = metin_oku(yol)[0]
        govde = on_bilgi(satirlar)[1]
        yeni = [_bag_satiri(s, i < govde, eslesme, notlar) for i, s in enumerate(satirlar)]
        fark = [i for i, (e, y) in enumerate(zip(satirlar, yeni, strict=True)) if e != y]
        if not fark:
            continue
        degisen.extend(f"bağ: {yol.relative_to(ayar.harita).as_posix()}:{i + 1}" for i in fark)
        if yaz:
            not_yaz(yol, yeni)
    return degisen


def _hatalar(ayar: Ayar) -> list[str]:
    return [str(b) for b in dogrula(ayar) if b.seviye == "hata"]


def _geri_al(ayar: Ayar, yedek: dict[Path, bytes]) -> None:
    for yol in _harita_notlari(ayar):
        if yol not in yedek:
            yol.unlink()  # taşımanın açtığı devam notu
    for yol, ham in yedek.items():
        if not yol.is_file() or yol.read_bytes() != ham:
            yol.write_bytes(ham)


def tasi(ayar: Ayar, kimlik: str, hedef: str, sim: bool = False, bagli: str = "kir") -> Tasima:
    """`kimlik` maddesini (altıyla) `hedef` alanına yeni kimlikle taşır. `sim`: hiçbir dosyaya yazmaz."""
    hd = _hedef_coz(ayar, hedef)
    if sim:
        return _tasi(ayar, kimlik, hd, yaz=False, bagli=bagli)
    ayarlar = [ayar, hd.ayar] if hd.dis else [ayar]
    with contextlib.ExitStack() as kilitler:
        # sabit sıra: karşılıklı iki taşıma birbirini beklemesin
        for a in sorted(ayarlar, key=lambda x: str(x.durum_dizini).casefold()):
            kilitler.enter_context(olay.Kilit(a.durum_dizini))
        once = [_hatalar(a) for a in ayarlar]
        yedek = [(a, {y: y.read_bytes() for y in _harita_notlari(a)}) for a in ayarlar]
        try:
            sonuc = _tasi(ayar, kimlik, hd, yaz=True, bagli=bagli)
            for a, eski_hata in zip(ayarlar, once, strict=True):
                sonra = _hatalar(a)
                if len(sonra) > len(eski_hata):
                    yeni = "; ".join([h for h in sonra if h not in eski_hata][:3])
                    raise YhHata(f"taşıma geri alındı, `yh dogrula` temiz değil ({a.ad}): {yeni}")
        except BaseException:
            for a, y in yedek:
                _geri_al(a, y)
            raise
        eski = next(iter(sonuc.eslesme))
        ek = {"proje": hd.proje} if hd.dis else {}
        islem._olay(ayar, "tasi", id=eski, yeni=sonuc.eslesme[eski], eslesme=sonuc.eslesme, **ek)
        if hd.dis:
            islem._olay(hd.ayar, "tasi", id=eski, yeni=sonuc.eslesme[eski], eslesme=sonuc.eslesme, proje=ayar.ad)
        islem._ustleri_kapat(ayar, eski)
        return sonuc


def _tasi(ayar: Ayar, kimlik: str, hd: _Hedef, yaz: bool, bagli: str = "kir") -> Tasima:
    h = Harita.yukle(ayar)
    kok = h.madde(kimlik)
    hh = Harita.yukle(hd.ayar) if hd.dis else h
    n = hh.alan_bul(hd.alan)
    if not n.kod:
        raise YhHata(f"alan notunda kod yok: {n.yol.name}")
    if not hd.dis and n.kod.lower() == kok.alan.kod.lower():
        raise YhHata(f"{kok.kod} zaten {n.kod} alanında")
    if yonlendirme_mi(kok):
        raise YhHata(f"{kok.kod} zaten taşınmış: {kok.deger('tasindi')}")
    dal = _dal(kok)
    _denetle(dal)
    asan_cikis: set[str] = set()
    if hd.dis:
        asan_cikis = _sinir_denetle(h, dal, bagli)
    yeni = _yeni_kimlikler(hd.ayar, hh, n, dal)
    eslesme_ext = (
        {d: f"ikinci:{ayar.ad}:{h.maddeler[d].kod}" for d in asan_cikis if d in h.maddeler}
        if bagli == "kir"
        else {}
    )
    geldigi = f"{ayar.ad}:{kok.kod}" if hd.dis and bagli == "kir" else None
    blok = _hedef_blogu(dal, yeni, eslesme_ext=eslesme_ext or None, geldigi=geldigi)
    not_baglari: list[str] = []
    if hd.dis:
        for i, s in enumerate(blok):
            if (cevrik := _not_bagi(s, ayar.ad)) is not None:
                not_baglari.append(f"not-bağı: {s.strip()[2:]} -> {cevrik.split(':: ', 1)[1].strip()}")
                blok[i] = cevrik
        if not_baglari and bagli == "birlikte":
            raise YhHata(f"proje sınırını aşan not bağı var, taşınmadı (--bagli kir): {', '.join(not_baglari[:5])}")
    eslesme = {m.id: yeni[m.id].id for m in dal}

    boyut = islem._bayt(n.satirlar) + islem._bayt(blok)
    if n.maddeler and boyut > islem.DEVAM_SINIRI:
        gerek = islem._bayt(blok)
        # dolu not: dal devam notuna kök olarak gider (MOT-BAS-7)
        n = (islem._devam_notu if yaz else _devam_adi)(hh, n, gerek)

    notlar = dict.fromkeys(eslesme, n.yol.stem)  # dolu notta hedef devam notu
    if hd.dis:  # hedef haritada yalnız taşınan blok yazılır; dal içi bağlar burada çevrilir (dependsOn zaten yeni)
        blok = [_bag_satiri(s, False, eslesme, notlar, gorev=False) for s in blok]
    kodlar = {m.id: n.kod.upper() + yeni[m.id].id[len(n.kod) :] for m in dal}
    ikinci_giris = (
        {m.id: f"ikinci:{hd.proje}:{kodlar[m.id]}" for m in dal} if hd.dis and bagli == "kir" else {}
    )
    metin = [f"{m.kod} -> {kodlar[m.id]} [{m.kutu}] {m.baslik}" for m in dal]
    yer = f"{hd.proje}:{n.kod}" if hd.dis else n.kod
    metin.append(f"hedef: {yer} ({n.yol.name}); kaynakta {len(dal)} yönlendirme satırı kalır")
    metin.extend(not_baglari)
    sonuc = Tasima(eslesme, metin, n)
    if not yaz:
        if not hd.dis:
            metin.extend(_baglari_yaz(ayar, eslesme, notlar, yaz=False))
        elif ikinci_giris:
            metin.extend(_kaynak_baglarini_guncelle(ayar, ikinci_giris, yaz=False))
        return sonuc

    # Kaynak değişiklikleri satır numaraları kaymadan önce hesaplanır; önce hedef yazılır (yarıda kalırsa kayıp olmaz).
    degisim: dict[int, tuple[Not, dict[int, list[str]]]] = {}
    for m in dal:
        _, satir_isi = degisim.setdefault(id(m.alan), (m.alan, {}))
        kendi = _kendi_satirlari(m)
        satir_isi[kendi[0]] = _yonlendirme_satirlari(m, hd.proje, kodlar[m.id])
        for j in kendi[1:]:
            satir_isi[j] = []

    konum = islem._kok_sonu(n)
    n.satirlar[konum:konum] = blok
    not_yaz(n.yol, n.satirlar)
    for kaynak, satir_isi in degisim.values():
        for j in sorted(satir_isi, reverse=True):
            kaynak.satirlar[j : j + 1] = satir_isi[j]
        not_yaz(kaynak.yol, kaynak.satirlar)
    if not hd.dis:
        metin.extend(_baglari_yaz(ayar, eslesme, notlar, yaz=True))
    elif ikinci_giris:
        metin.extend(_kaynak_baglarini_guncelle(ayar, ikinci_giris, yaz=True))
    return sonuc
