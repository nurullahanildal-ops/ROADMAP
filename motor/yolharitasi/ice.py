"""İçe aktarma ve kapsam (TASARIM §13, §16 Y5, §22.3): var olan kayıtları maddeye çevirir; `yh kapsam` kaybolanı gösterir.

Her kaynak birimi bir `ice::` anahtarı taşır (kaynak + sabit metin karması). İçe aktarma eksilen birimleri ekler, var olana
dokunmaz (yeniden çalıştırılabilir). Bağdaştırıcılar `.yolharitasi.toml` `[[ice]]` listesinden gelir.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar, sablon_oku
from .bicim import madde_satiri, not_yaz, on_bilgi
from .harita import Harita
from .hata import YhHata
from .islem import GECERSIZ_AD, kategori_not_adi, kullanilmis_kimlikler
from .metin import sade

MD_TEMIZ = re.compile(r"\*\*|__|`|\[\[|\]\]")
KUTU_RE = re.compile(r"^(\s*)[-*] \[( |~|x|X)\] (.+)$")


@dataclass
class Birim:
    anahtar: str
    alan_kod: str
    alan_baslik: str
    kategori: str
    baslik: str
    kutu: str = " "
    alanlar: dict[str, str] = field(default_factory=dict)
    alan_amac: str = ""
    onceki: str = ""  # zincir: önceki birimin anahtarı (dependsOn)


def _karma(metin: str) -> str:
    return hashlib.sha256(sade(" ".join(metin.split())).encode("utf-8")).hexdigest()[:8]


def _temiz(metin: str, sinir: int = 140) -> str:
    t = MD_TEMIZ.sub("", metin).strip().rstrip(":").strip()
    t = " ".join(t.split())
    return t if len(t) <= sinir else t[: sinir - 1].rstrip() + "…"


KISI_ELI = re.compile(
    r"kisi(nin)? (kendi )?(ses|goz|tarayici|dene|eli|konus)|kisinin (kendi|goz|eli|dene)|kisi gozu|kisi dene|olcum gunu|aparat"
    r"|basligi tak|gozle\b|kisi konusunca|(^|\s)kisi:|kisiyle"
)


def kisi_eli_mi(metin: str) -> bool:
    """İçe aktarma sezgisi: satır kişinin canlı denemesini / gözünü / elini istiyor mu (sıraya değil "Senden"e)."""
    return bool(KISI_ELI.search(sade(metin)))


def kategori_bul(ayar: Ayar, metin: str, varsayilan: str = "") -> str:
    """`[ice_kategori]` kök sözcük kuralları: kategori kodu → sözcükler. Sıra ayardaki kategori sırasıdır. Projede tablo yoksa
    şablonunki (`donanim-3b`: `src` → BET, model → MOD) ve şablon varsayılanı; projede olmayan kategoriye düşmez. Proje kendi
    tablosunu verirse şablon hiç kullanılmaz: varsayılan projeninki ya da ilk kategori (MOT-BAS-15)."""
    sab: dict[str, Any] = {}
    if not ayar.ham.get("ice_kategori"):
        try:
            sab = sablon_oku(ayar.sablon)
        except YhHata:
            sab = {}
    kurallar: dict[str, Any] = dict(ayar.ham.get("ice_kategori") or sab.get("ice_kategori") or {})
    s = sade(metin)
    for k in ayar.kategoriler:
        for kok in kurallar.get(k.kod, []):
            if re.search(r"(?<![a-z0-9])" + re.escape(sade(str(kok))), s):
                return k.kod
    if varsayilan:
        return varsayilan
    if ayar.ham.get("ice_varsayilan_kategori"):
        return str(ayar.ham["ice_varsayilan_kategori"])
    kodlar = [k.kod for k in ayar.kategoriler]
    sab_var = str(sab.get("ice_varsayilan_kategori") or "")
    return sab_var if sab_var in kodlar else (kodlar[0] if kodlar else "")


def _r_kod(metin: str) -> str:
    m = re.search(r"\b([A-Z]+)-(\d+)", metin)
    return f"{m.group(1)[0]}{m.group(2)}" if m else re.sub(r"[^A-Z0-9]", "", sade(metin).upper())[:6] or "GEN"


# --- bağdaştırıcılar ---


def defter(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """PROGRESS biçimi: `### R-NNN (tarih) — başlık` blokları (açık) + kapalı istekler tek satır."""
    yol = ayar.kok / str(ka["yol"])
    satirlar = yol.read_text(encoding="utf-8").split("\n")
    rel = str(ka["yol"])
    birimler: list[Birim] = []
    bolge = ""
    blok_id = blok_baslik = kat = ""
    bitmis: list[str] = []

    def bitenleri_kapat() -> None:
        if bitmis and blok_id:
            birimler.append(
                Birim(
                    f"defter:{blok_id}:biten",
                    f"{kat}-{_r_kod(blok_id)}",
                    f"{blok_id} {blok_baslik}"[:80],
                    kat,
                    f"Biten: {len(bitmis)} satır ({blok_id} defter kaydı)",
                    "x",
                    {"kanit": f"dosya: {rel}", "kaynak": f"{rel} {blok_id}"},
                )
            )

    for s in satirlar:
        if s.startswith("## "):
            bitenleri_kapat()
            bitmis = []
            blok_id = ""
            bolge = "acik" if "Açık" in s else "kapali" if "Kapalı" in s else ""
            continue
        if bolge == "acik":
            m = re.match(r"^### ((?:R|DEV)-\d+)\s*(?:\([^)]*\))?\s*[—-]+\s*(.+)$", s)
            if m:
                bitenleri_kapat()
                bitmis = []
                blok_id, blok_baslik = m.group(1), _temiz(m.group(2), 70)
                kat = str(dict(ka.get("kategori_esle", {})).get(blok_id) or kategori_bul(ayar, blok_baslik))
                continue
            if not blok_id:
                continue
            alan_kod, alan_baslik = f"{kat}-{_r_kod(blok_id)}", f"{blok_id} {blok_baslik}"[:80]
            mk = KUTU_RE.match(s)
            if mk and not mk.group(1):
                metin = mk.group(3)
                if mk.group(2) in "xX":
                    bitmis.append(metin)
                    continue
                ek = {"kaynak": f"{rel} {blok_id}"}
                if mk.group(2) == "~":
                    ek["not"] = "defterde [~] yarım"
                if kisi_eli_mi(metin):
                    ek["kisi"] = "el"
                birimler.append(Birim(f"defter:{blok_id}:{_karma(metin)}", alan_kod, alan_baslik, kat, _temiz(metin), " ", ek))
            elif s.startswith("- KİŞİYE SORULACAK:"):
                soru = s.split(":", 1)[1].strip()
                birimler.append(
                    Birim(
                        f"defter:{blok_id}:soru:{_karma(soru)}",
                        alan_kod,
                        alan_baslik,
                        kat,
                        _temiz("Kişi kararı: " + soru),
                        "?",
                        {"soru": _temiz(soru, 300), "kaynak": f"{rel} {blok_id}"},
                    )
                )
        elif bolge == "kapali":
            m = re.match(r"^- (?:\*\*)?((?:R|DEV)-\d+)\b[^—]*?(?:\*\*)?\s*[—:]\s*(.*)$", s)
            if m:
                k = str(ka.get("kapali_kategori", "YON"))
                kapali_sayac = sum(1 for x in birimler if x.anahtar.startswith("defter-kapali:"))
                birimler.append(
                    Birim(
                        f"defter-kapali:{m.group(1)}:{_karma(s)}",
                        f"{k}-KAPALI{kapali_sayac // 40 + 1}",
                        f"Kapalı istekler (defter) {kapali_sayac // 40 + 1}",
                        k,
                        _temiz(f"{m.group(1)} {m.group(2)}", 120),
                        "x",
                        {"kanit": f"dosya: {rel}"},
                    )
                )
    bitenleri_kapat()
    return birimler


def kutucuk(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Markdown dosyalarındaki açık `- [ ]` kutucukları (dosya başına bir alan)."""
    birimler = []
    for p in sorted(ayar.kok.glob(str(ka["desen"]))):
        rel = p.relative_to(ayar.kok).as_posix()
        satirlar = p.read_text(encoding="utf-8").split("\n")
        baslik = next((s[2:].strip() for s in satirlar if s.startswith("# ")), p.stem)
        esle = dict(ka.get("kategori_esle", {}))
        kat = str(esle.get(p.stem) or ka.get("kategori") or kategori_bul(ayar, p.stem + " " + baslik))
        bolum = ""
        for s in satirlar:
            if s.startswith("#"):
                bolum = s.lstrip("#").strip()
            mk = KUTU_RE.match(s)
            if mk and mk.group(2) in " ~":
                metin = mk.group(3)
                ek = {"kaynak": f"[[{p.stem}#{_temiz(bolum, 60)}]]" if bolum else f"[[{p.stem}]]"}
                birimler.append(
                    Birim(
                        f"kutucuk:{rel}:{_karma(metin)}",
                        f"{kat}-{_r_kod(p.stem)}P",
                        _temiz(baslik, 80),
                        kat,
                        _temiz(metin),
                        " ",
                        ek,
                    )
                )
    return birimler


DIZIN_KAPALI = {"rejected": "-", "cancelled": "-", "iptal": "-", "done": "x", "bitti": "x"}


def dizin_birimi(p: Path, ka: dict[str, Any], rel: str) -> Birim:
    """Bir istek dosyası → madde. Ön bilgide `status` (rejected / done → kapalı); başlık: sözün kendisi ya da `# ` başlığı."""
    satirlar = p.read_text(encoding="utf-8").split("\n")
    on, govde_basi, _ = on_bilgi(satirlar)
    baslik = next((s[2:].strip() for s in satirlar[govde_basi:] if s.startswith("# ")), p.stem)
    soz = next((s[1:].strip() for s in satirlar[govde_basi:] if s.startswith("> ") and s[1:].strip()), "")
    soz = re.sub(r"(?i)^kendini geliştir:\s*", "", soz)
    metin = f"{p.stem}: {soz}" if soz and "kendi gelişimini istiyor" in baslik else baslik
    durum = str(on.get("status", "")) if isinstance(on.get("status", ""), str) else ""
    kutu = DIZIN_KAPALI.get(durum, " ")
    ek = {"kaynak": f"[[{p.stem}]]"}
    if kutu == "x":
        ek["kanit"] = f"dosya: {rel}/{p.name}"
    elif kutu == "-":
        ek["iptal"] = f"istek durumu {durum} ({p.name})"
    return Birim(f"dizin:{p.stem}", str(ka["alan"]), str(ka["alan_baslik"]), str(ka["kategori"]), _temiz(metin), kutu, ek)


def dizin(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Klasördeki her dosya bir madde (ör. dev-inbox `DEV-*.md`; alt klasörler — `done/` — sayılmaz)."""
    d = ayar.kok / str(ka["yol"])
    return [dizin_birimi(p, ka, str(ka["yol"])) for p in sorted(d.glob(str(ka.get("desen", "*.md"))))]


def _bolum_satirlari(satirlar: list[str], baslik: str) -> list[str]:
    bas = next((i for i, s in enumerate(satirlar) if s.startswith("#") and baslik in s), None)
    if bas is None:
        raise YhHata(f"bölüm yok: {baslik}")
    seviye = len(satirlar[bas]) - len(satirlar[bas].lstrip("#"))
    son = next(
        (
            j
            for j in range(bas + 1, len(satirlar))
            if satirlar[j].startswith("#") and len(satirlar[j]) - len(satirlar[j].lstrip("#")) <= seviye
        ),
        len(satirlar),
    )
    return satirlar[bas + 1 : son]


def bolum(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Bir başlığın altındaki üst düzey liste öğeleri ve tablo satırları."""
    rel = str(ka["yol"])
    satirlar = (ayar.kok / rel).read_text(encoding="utf-8").split("\n")
    atla = [sade(str(x)) for x in ka.get("atla", [])]
    birimler: list[Birim] = []
    for s in _bolum_satirlari(satirlar, str(ka["baslik"])):
        metin = ""
        if re.match(r"^([-*]|\d+\.) ", s):
            metin = re.sub(r"^([-*]|\d+\.) (\[.\] )?", "", s)
        elif s.startswith("|") and not set(s.replace("|", "").strip()) <= set("-: "):
            hucre = [h.strip() for h in s.strip().strip("|").split("|")]
            metin = " — ".join(h for h in hucre[:2] if h)
            if birimler == [] and ka.get("tablo_basligi_atla", True) and not any(c.isdigit() for c in hucre[0]):
                ka = {**ka, "tablo_basligi_atla": False}
                continue
        if not metin or any(a in sade(metin) for a in atla):
            continue
        kutu = str(ka.get("kutu", " "))
        ek = {"kaynak": f"[[{Path(rel).stem}#{ka['baslik']}]]"}
        if kutu == "?":
            ek["soru"] = _temiz(metin, 300)
        for alan in ("kisi", "onay", "oncelik"):
            if ka.get(alan):
                ek[alan] = str(ka[alan])
        birimler.append(
            Birim(
                f"bolum:{rel}:{_karma(metin)}",
                str(ka["alan"]),
                str(ka["alan_baslik"]),
                str(ka["kategori"]),
                _temiz(metin),
                kutu,
                ek,
            )
        )
    return birimler


def ayir(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Desene uyan satırı ayırıcıyla böler (ör. R-091 `Faz listesi: F0 … · F1 … ·`); `zincir` sırayla bağlar."""
    rel = str(ka["yol"])
    satir = next((s for s in (ayar.kok / rel).read_text(encoding="utf-8").split("\n") if re.search(str(ka["desen"]), s)), None)
    if satir is None:
        raise YhHata(f"satır yok: {ka['desen']} ({rel})")
    govde = re.sub(str(ka["desen"]), "", satir).strip().rstrip(".")
    birimler: list[Birim] = []
    for parca in [p.strip() for p in govde.split(str(ka.get("ayirici", " · "))) if p.strip()]:
        bitti = bool(ka.get("bitti")) and str(ka["bitti"]) in parca
        ek: dict[str, str] = {"kaynak": f"{rel}"}
        if bitti:
            ek["kanit"] = f"dosya: {rel}"
        for alan in ("kisi", "onay"):
            if ka.get(alan) and not bitti:
                ek[alan] = str(ka[alan])
        b = Birim(
            f"ayir:{rel}:{_karma(parca.split()[0])}",
            str(ka["alan"]),
            str(ka["alan_baslik"]),
            str(ka["kategori"]),
            _temiz(parca.replace(str(ka.get("bitti", "\0")), "")),
            "x" if bitti else " ",
            ek,
        )
        if ka.get("zincir") and birimler and not bitti:
            b.onceki = birimler[-1].anahtar
        birimler.append(b)
    return birimler


def basliklar(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Vizyon belgesinin `# ` bölümleri havuz maddesi olur (başlanmamış iş sıraya girmez); `bolum_boyu` bölümde bir alan."""
    rel = str(ka["yol"])
    satirlar = (ayar.kok / rel).read_text(encoding="utf-8").split("\n")
    boy = int(ka.get("bolum_boyu", 40))
    birimler: list[Birim] = []
    kod_blogu = False
    for s in satirlar:
        if s.startswith("```"):
            kod_blogu = not kod_blogu
        if kod_blogu or not s.startswith("# "):
            continue
        b = _temiz(s[2:])
        parca = len(birimler) // boy + 1
        birimler.append(
            Birim(
                f"baslik:{rel}:{len(birimler)}:{_karma(b)}",
                f"{ka['kategori']}-{ka.get('alan_onek', 'VZ')}{parca}",
                f"{ka.get('alan_baslik', 'Vizyon')} {parca}",
                str(ka["kategori"]),
                b,
                " ",
                {"onay": "havuz", "kaynak": f"[[{Path(rel).stem}#{b[:60]}]]"},
            )
        )
    return birimler


def kod(ayar: Ayar, ka: dict[str, Any]) -> list[Birim]:
    """Kod dosyası listesinden envanter maddesi (ör. Node ses yolu → ağ geçidi taşıma)."""
    birimler = []
    for g in ka["dosyalar"]:
        p = ayar.kok / str(g)
        if not p.is_file():
            raise YhHata(f"envanter dosyası yok: {g}")
        satir = p.read_text(encoding="utf-8", errors="replace").count("\n") + 1
        ek = {"dosyalar": str(g), "kaynak": str(ka.get("kaynak", "")) or str(g)}
        for alan in ("oncelik", "kisi", "efor"):
            if ka.get(alan):
                ek[alan] = str(ka[alan])
        if ka.get("kabul"):
            ek["kabul"] = str(ka["kabul"]).format(ad=p.name)
        ek["boyut"] = "S" if satir < 150 else "M" if satir < 500 else "L"
        birimler.append(
            Birim(
                f"kod:{g}",
                str(ka["alan"]),
                str(ka["alan_baslik"]),
                str(ka["kategori"]),
                str(ka.get("baslik", "{ad}")).format(ad=p.name, satir=satir),
                " ",
                ek,
                str(ka.get("amac", "")),
            )
        )
    return birimler


BAGDASTIRICI = {
    "defter": defter,
    "kutucuk": kutucuk,
    "dizin": dizin,
    "bolum": bolum,
    "ayir": ayir,
    "basliklar": basliklar,
    "kod": kod,
}


def birimler(ayar: Ayar) -> list[Birim]:
    sonuc: list[Birim] = []
    for ka in ayar.ham.get("ice", []):
        tur = str(ka.get("tur"))
        if tur not in BAGDASTIRICI:
            raise YhHata(f"[[ice]] tur {' | '.join(BAGDASTIRICI)} ({tur})")
        sonuc += BAGDASTIRICI[tur](ayar, dict(ka))
    return sonuc


def _var_olanlar(h: Harita) -> set[str]:
    return {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}


def kapsam(ayar: Ayar) -> list[Birim]:
    """Kaynakta olup haritada maddesi olmayan birimler (kayıp iş). Boş olmalı (§17.2)."""
    var = _var_olanlar(Harita.yukle(ayar))
    return [b for b in birimler(ayar) if b.anahtar not in var]


def ice_aktar(ayar: Ayar, kuru: bool = False, dosya_ajani: bool = True) -> dict[str, Any]:
    """Eksik birimleri ekler; var olanlara dokunmaz. Alan notu yoksa açar. Toplu yazar (alan başına bir yazım).
    Ekleme olduysa ucuz ajan turu (MOT-KOS-76b) dosyasız hazır işlere dosya tahmini yazar (notlara değil)."""
    r = _ice_aktar(ayar, kuru)
    if dosya_ajani and not kuru and r.get("eklenen"):
        from . import dosya_ajan

        try:
            if n := len(dosya_ajan.tur(ayar, neden="ice")):
                r["dosya_tahmini"] = n
        except Exception:  # noqa: BLE001 — tahmin turu içe aktarmayı bozmaz
            pass
    return r


def _ice_aktar(ayar: Ayar, kuru: bool) -> dict[str, Any]:
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        var = _var_olanlar(h)
        eksik = [b for b in birimler(ayar) if b.anahtar not in var]
        if kuru:
            return {"eklenecek": len(eksik), "alan": len({b.alan_kod for b in eksik})}
        kullanilmis = kullanilmis_kimlikler(ayar, h)
        anahtar_kimlik = {v: m.id for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
        gruplar: dict[str, list[Birim]] = {}
        for b in eksik:
            gruplar.setdefault(b.alan_kod, []).append(b)
        alan_sayisi = 0
        for alan_kod, liste in gruplar.items():
            n = next((x for x in h.notlar if x.kod.upper() == alan_kod.upper()), None)
            if n is None:
                kat = next((k for k in ayar.kategoriler if k.kod == liste[0].kategori), None)
                if kat is None:
                    raise YhHata(f"kategori yok: {liste[0].kategori} ({alan_kod})")
                kat_not = kategori_not_adi(kat.ad)
                dosya = GECERSIZ_AD.sub("", liste[0].alan_baslik).strip() or alan_kod
                yol = ayar.harita / "alanlar" / kat_not / f"{dosya}.md"
                satirlar = [
                    "---",
                    "tur: alan",
                    f'kategori: "[[{kat_not}]]"',
                    f"kod: {alan_kod}",
                    "kaynak_tur: ice",
                    "---",
                    f"# {liste[0].alan_baslik}",
                    "",
                ]
                if liste[0].alan_amac:
                    satirlar += [f"Amaç: {liste[0].alan_amac}", ""]
                en_buyuk = 0
                alan_sayisi += 1
            else:
                yol, satirlar = n.yol, list(n.satirlar)
                en_buyuk = 0
                for m in n.maddeler:
                    if m.ust is None and m.numara.isdigit():
                        en_buyuk = max(en_buyuk, int(m.numara))
            onek = alan_kod.lower() + "-"
            for k in kullanilmis:
                if k.startswith(onek) and k[len(onek) :].isdigit():
                    en_buyuk = max(en_buyuk, int(k[len(onek) :]))
            for b in liste:
                en_buyuk += 1
                kimlik = f"{onek}{en_buyuk}"
                bag = [anahtar_kimlik[b.onceki]] if b.onceki in anahtar_kimlik else []
                st = madde_satiri("", str(en_buyuk), b.baslik, kimlik, bag)
                satirlar.append(st[:3] + b.kutu + st[4:] if b.kutu != " " else st)
                for ad, deger in b.alanlar.items():
                    satirlar.append(f"  - {ad}:: {deger}")
                satirlar.append(f"  - ice:: {b.anahtar}")
                anahtar_kimlik[b.anahtar] = kimlik
                kullanilmis.add(kimlik)
                olay.yaz(ayar.durum_dizini, "ekle", id=kimlik, ice=b.anahtar)
            not_yaz(yol, satirlar)
        olay.yaz(ayar.durum_dizini, "ice", eklenen=len(eksik), yeni_alan=alan_sayisi)
        return {"eklenen": len(eksik), "yeni_alan": alan_sayisi}


# [[ice]] bağdaştırıcılarının yazdığı anahtar önekleri. `yarim:` / `denetim:` / `ayikla:` / `bosluk:` gibi başka üreticilerin
# anahtarları [[ice]] kaynağından gelmez; "kaynakta yok" sayılmaz (MOT-BAS-12).
ICE_ONEK = ("defter:", "defter-kapali:", "kutucuk:", "dizin:", "bolum:", "ayir:", "baslik:", "kod:")


def kaynagi_kapanan(ayar: Ayar) -> list[tuple[str, str]]:
    """Kaynakta artık olmayan (kapanmış ya da değişmiş) ama haritada açık duran içe aktarma maddeleri: (kod, başlık).

    Yalnız [[ice]] birim anahtarlarına bakar (`ICE_ONEK`); başka üreticilerin `ice::` anahtarları burada sayılmaz."""
    simdi = {b.anahtar for b in birimler(ayar)}
    h = Harita.yukle(ayar)
    sonuc = []
    for m in h.maddeler.values():
        anahtar = str(m.deger("ice") or "")
        if m.yaprak and m.kutu in " /?!" and anahtar.startswith(ICE_ONEK) and anahtar not in simdi:
            sonuc.append((m.kod, m.baslik))
    return sonuc
