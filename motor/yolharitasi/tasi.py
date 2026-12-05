"""Taşıma çekirdeği (F-0063, MOT-DZN-1a): madde ya da dalı kaynaktan keser, hedef alanda yeni kimlikle yazar.

Kaynakta her taşınan maddenin yerinde yönlendirme satırı kalır: `[-]` ve `tasindi:: <proje>:<yeni kod>` (K-0289). Eski
kimlik çözülmeye devam eder, numarası yeniden kullanılmaz. Haritadaki bağlar (`dependsOn`, `bulundu::`, `kaynak::`, ön
bilgideki madde alanları, blok ref'ler) yeni kimliklere yazılır (MOT-DZN-1b). Taşıma `tasi` olayı yazar; sonunda
`yh dogrula` taşımadan öncekinden çok hata verirse bütün notlar eski haline döner.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

from . import islem, olay
from .ayar import Ayar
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
_ON_BAG = re.compile(r"^(?P<bas>(?:madde|cozum|dugum|bulundu|kaynak): *)(?P<deger>[A-Za-z0-9-]+)(?P<son>\s*)$")


@dataclass
class Tasima:
    eslesme: dict[str, str]  # eski kimlik -> yeni kimlik
    satirlar: list[str]  # insan için: ne oldu / ne olacak
    hedef: Not  # dalın yazıldığı not (dolu alanda devam notu)


def yonlendirme_mi(m: Madde) -> bool:
    """Taşınmış maddenin kaynakta kalan satırı. `tasindi::` değerinde `:` yoksa eski alan işaretidir (`yh yeniden`)."""
    return m.kutu == "-" and ":" in (m.deger("tasindi") or "")


def _hedef_alani(ayar: Ayar, hedef: str) -> str:
    proje, ayrac, alan = hedef.strip().rpartition(":")
    if ayrac and proje.strip().casefold() not in {ayar.ad.casefold(), ayar.kod.casefold()}:
        raise YhHata(f"projeler arası taşıma henüz yok (MOT-DZN-2): {proje.strip()}")
    if not alan.strip():
        raise YhHata("--hedef [proje:]ALAN gerekli")
    return alan.strip()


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


def _hedef_blogu(dal: list[Madde], yeni: dict[str, Madde]) -> list[str]:
    eslesme = {eski: y.id for eski, y in yeni.items()}
    birim = "\t" if "\t" in "".join(m.girinti_ham for m in dal) else "  "
    derinlik: dict[str, int] = {}
    satirlar: list[str] = []
    for i, m in enumerate(dal):
        assert i == 0 or m.ust is not None
        derinlik[m.id] = 0 if i == 0 or m.ust is None else derinlik[m.ust.id] + 1
        girinti = birim * derinlik[m.id]
        satirlar.append(_baslik_satiri(m, yeni[m.id], girinti, eslesme))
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


def _bag_satiri(s: str, on: bool, eslesme: dict[str, str], notlar: dict[str, str]) -> str:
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
    if not on and GOREV_RE.match(s):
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


def tasi(ayar: Ayar, kimlik: str, hedef: str, sim: bool = False) -> Tasima:
    """`kimlik` maddesini (altıyla) `hedef` alanına yeni kimlikle taşır. `sim`: hiçbir dosyaya yazmaz."""
    alan = _hedef_alani(ayar, hedef)
    if sim:
        return _tasi(ayar, kimlik, alan, yaz=False)
    with olay.Kilit(ayar.durum_dizini):
        once = _hatalar(ayar)
        yedek = {y: y.read_bytes() for y in _harita_notlari(ayar)}
        try:
            sonuc = _tasi(ayar, kimlik, alan, yaz=True)
            sonra = _hatalar(ayar)
            if len(sonra) > len(once):
                yeni = "; ".join([h for h in sonra if h not in once][:3])
                raise YhHata(f"taşıma geri alındı, `yh dogrula` temiz değil: {yeni}")
        except BaseException:
            _geri_al(ayar, yedek)
            raise
        eski = next(iter(sonuc.eslesme))
        islem._olay(ayar, "tasi", id=eski, yeni=sonuc.eslesme[eski], eslesme=sonuc.eslesme)
        islem._ustleri_kapat(ayar, eski)
        return sonuc


def _tasi(ayar: Ayar, kimlik: str, alan: str, yaz: bool) -> Tasima:
    h = Harita.yukle(ayar)
    kok = h.madde(kimlik)
    n = h.alan_bul(alan)
    if not n.kod:
        raise YhHata(f"alan notunda kod yok: {n.yol.name}")
    if n.kod.lower() == kok.alan.kod.lower():
        raise YhHata(f"{kok.kod} zaten {n.kod} alanında")
    if yonlendirme_mi(kok):
        raise YhHata(f"{kok.kod} zaten taşınmış: {kok.deger('tasindi')}")
    dal = _dal(kok)
    _denetle(dal)
    yeni = _yeni_kimlikler(ayar, h, n, dal)
    blok = _hedef_blogu(dal, yeni)

    boyut = islem._bayt(n.satirlar) + islem._bayt(blok)
    if n.maddeler and boyut > islem.DEVAM_SINIRI:
        gerek = islem._bayt(blok)
        if yaz:
            n = islem._devam_notu(h, n, gerek)  # dolu not: dal devam notuna kök olarak gider (MOT-BAS-7)

    proje = ayar.ad
    kodlar = {m.id: n.kod.upper() + yeni[m.id].id[len(n.kod) :] for m in dal}
    metin = [f"{m.kod} -> {kodlar[m.id]} [{m.kutu}] {m.baslik}" for m in dal]
    metin.append(f"hedef: {n.kod} ({n.yol.name}); kaynakta {len(dal)} yönlendirme satırı kalır")
    eslesme = {m.id: yeni[m.id].id for m in dal}
    notlar = dict.fromkeys(eslesme, n.yol.stem)
    sonuc = Tasima(eslesme, metin, n)
    if not yaz:
        metin.extend(_baglari_yaz(ayar, eslesme, notlar, yaz=False))
        return sonuc

    # Kaynak değişiklikleri satır numaraları kaymadan önce hesaplanır; önce hedef yazılır (yarıda kalırsa kayıp olmaz).
    degisim: dict[int, tuple[Not, dict[int, list[str]]]] = {}
    for m in dal:
        _, satir_isi = degisim.setdefault(id(m.alan), (m.alan, {}))
        kendi = _kendi_satirlari(m)
        satir_isi[kendi[0]] = _yonlendirme_satirlari(m, proje, kodlar[m.id])
        for j in kendi[1:]:
            satir_isi[j] = []

    konum = islem._kok_sonu(n)
    n.satirlar[konum:konum] = blok
    not_yaz(n.yol, n.satirlar)
    for kaynak, satir_isi in degisim.values():
        for j in sorted(satir_isi, reverse=True):
            kaynak.satirlar[j : j + 1] = satir_isi[j]
        not_yaz(kaynak.yol, kaynak.satirlar)
    metin.extend(_baglari_yaz(ayar, eslesme, notlar, yaz=True))
    return sonuc
