"""Sorgu motor taraması (MOT-SRG-1b, F-0009, TASARIM §27): jeton harcamayan 11 geçiş, A–K.

A çelişen karar · B kod ↔ karar · C CLAUDE.md ↔ harita · D amaçsız madde · E test edilemez kabul ·
F yinelenen açık madde · G bayat bağ · H kilometre sırası ters bağımlılık · I denemesiz riskli karar ·
J TASARIM ↔ gerçek dizin · K çürüyen varsayıma dayanan karar (MOT-SRG-11b).
Düzen geçişleri (F-0063): L yanlış yer (MOT-DZN-3a), M sıra (MOT-DZN-3b), N gereklilik (MOT-DZN-3c); `sayim`de yalnız
bulgusu varsa görünür. N alan maddede D bulgusu yinelenmez.
Her bulgu `{gecis, onem, ozet, kanit}`; kanıt `dosya:satır` (kök'e göreli). En çok 50 bulgu, önem sırasıyla; taşan sayılır.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from . import bilgi, metin, olay, proje, sahiplik, sira, sorgu_paket
from .ayar import Ayar
from .bicim import BITMIS, Madde, Not, not_ayristir
from .harita import Harita
from .hata import YhHata

EN_COK = 50
RISKLI_ANIM = 5  # I geçişi: haritada bu kadar anılan karar yük taşır
GECISLER = {
    "A": "çelişen karar",
    "B": "kod ↔ karar",
    "C": "CLAUDE.md ↔ harita",
    "D": "amaçsız madde",
    "E": "test edilemez kabul",
    "F": "yinelenen açık madde",
    "G": "bayat bağ",
    "H": "kilometre sırası ters bağımlılık",
    "I": "denemesiz riskli karar",
    "J": "TASARIM ↔ gerçek dizin",
    "K": "çürüyen varsayıma dayanan karar",
}
DUZEN_GECISLERI = {"L": "yanlış yer", "M": "sıra", "N": "gereklilik"}  # F-0063: haritanın düzeni
N_GUN = 30  # bu kadar gündür olayı olmayan madde "uzun süre dokunulmamış" sayılır
L_ESIK = 0.6  # aday alan, maddenin köklerinin (ağırlıklı) en az bu kadarını karşılamalı
L_FARK = 0.35  # ve kendi alanından en az bu kadar yüksek olmalı ("belirgin daha çok")
L_ORTAK = 4  # en az bu kadar ortak kök; daha kısa metin yargılanmaz
L_BUYUK = 15  # alanda her bu kadar madde için sözcüğün geçmesi gereken madde sayısı bir artar
_YOL = re.compile(r"`((?:[\w.\-]+/)+[\w.\-]+\.(?:py|md|json|toml|jsonl))`")
_MADDE_KOD = re.compile(r"\b([A-Z]{2,5}-[A-Z]{2,5}-\d+[a-z]?)\b")  # karar kimliği (K-nnnn) buna uymaz: _KARAR_KOD
_KARAR_KOD = re.compile(r"\bK-\d{4}\b")
# vb / vs yalnız küçük harf: "VS Code" kısaltması belirsiz sözcük değil
_BELIRSIZ = re.compile(r"\b(uygun|iyi|hızlı|kolay|düzgün|gerekirse|ve benzeri)\b|(?-i:\b(?:vb|vs)\b\.?)", re.IGNORECASE)
_TESTLI = re.compile(r"\(test\b")  # "(test)" ya da "(test: …)"
_DENEME = re.compile(r"deneme|ölçüm|ölçül|kanıt|test|prototip|kuru koşu", re.IGNORECASE)


def _goreli(ayar: Ayar, yol: Path) -> str:
    for kok in (ayar.kok, ayar.kod_kok):
        try:
            return yol.resolve().relative_to(kok.resolve()).as_posix()
        except ValueError:
            continue
    return yol.as_posix()


def _madde_kanit(ayar: Ayar, m: Madde) -> str:
    return f"{_goreli(ayar, m.alan.yol)}:{m.satir + 1}"  # Madde.satir 0 tabanlı, kanıt 1 tabanlı


def _karar_kanit(ayar: Ayar, k: bilgi.Karar) -> str:
    return f"{_goreli(ayar, k.yol)}:1"


ADR_PUAN = 3  # projenin ADR'si yük taşıyan seçimde proje çapında yh kararı kadar (anım 1 + kapsam 2) ağırlık alır
ADR_SAYISI = 200
_ADR_YOL = re.compile(r"(?i)(^|/)(adrs?|decisions?|kararlar)(/|[-_]?\d)")
_ADR_ESKI = re.compile(r"(?is)\b(status|durum)\b\W{0,20}(superseded|deprecated|rejected|yerine geçildi|reddedildi)")
_ADR_ATLA = {"node_modules", "venv", "__pycache__", "dist", "build", "vendor", "site-packages"}


def hat_yarim(m: Madde, h: Harita) -> bool:
    """yh'nin yarım hat adım maddesi (kendisi ya da atası `hat:: yarim`): projenin kararı değil, yh'nin iş adımı (MOT-BAS-68)."""
    return any(x.deger("hat") == "yarim" for x in [m, *h.atalar(m)])


def proje_kararlari(ayar: Ayar, sinir: int = ADR_SAYISI) -> list[dict[str, Any]]:
    """Projede bulunan ADR / karar belgeleri (`adr/`, `decisions/`, `kararlar/` klasörü ya da `adr-001.md`): her biri
    {tur: adr, id: göreli yol, metin: ilk başlık, puan}. Harita klasörü, gizli ve bağımlılık klasörleri atlanır; durumu
    superseded / deprecated / rejected olan belge yük taşımaz (MOT-BAS-68)."""
    kok = ayar.kod_kok.resolve()
    harita = ayar.harita.resolve()
    sonuc: list[dict[str, Any]] = []
    for dizin, altlar, adlar in os.walk(kok):
        d = Path(dizin)
        altlar[:] = sorted(a for a in altlar if not a.startswith(".") and a not in _ADR_ATLA and (d / a).resolve() != harita)
        for ad in sorted(adlar):
            if not ad.lower().endswith(".md") or ad.lower() in ("readme.md", "index.md", "template.md"):
                continue
            yol = d / ad
            goreli = yol.relative_to(kok).as_posix()
            if not _ADR_YOL.search(goreli):
                continue
            try:
                bas = "\n".join(yol.read_text(encoding="utf-8", errors="replace").splitlines()[:40])
            except OSError:
                continue
            if _ADR_ESKI.search(bas):
                continue
            baslik = next((s.lstrip("#").strip() for s in bas.splitlines() if s.startswith("# ")), yol.stem)
            sonuc.append({"tur": "adr", "id": goreli, "metin": baslik, "puan": ADR_PUAN})
            if len(sonuc) >= sinir:
                return sonuc
    return sonuc


def _b(gecis: str, onem: str, ozet: str, kanit: str) -> dict[str, Any]:
    return {"gecis": gecis, "onem": onem, "ozet": ozet, "kanit": kanit}


def _acik_yaprak(h: Harita) -> list[Madde]:
    return [m for m in h.maddeler.values() if m.yaprak and h.etkin(m) not in BITMIS and h.etkin(m) not in "-"]


def _benzerlik(a: str, b: str) -> float:
    """Sözcük kümesi Jaccard benzerliği (0–1)."""
    x, y = set(_norm(a).split()), set(_norm(b).split())
    return len(x & y) / len(x | y) if x | y else 0.0


def _anilan_kimlikler(k: bilgi.Karar) -> set[str]:
    """Kararın soru ve cevabında andığı madde ve karar kimlikleri."""
    t = k.soru + " " + k.cevap
    return set(_MADDE_KOD.findall(t)) | set(_KARAR_KOD.findall(t))


def gecis_a(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Aynı düğümde aynı soruya (konu etiketi ortak, soru metni benzer) farklı cevap veren iki karar."""
    sonuc: list[dict[str, Any]] = []
    gruplar: dict[tuple[str, str], list[bilgi.Karar]] = {}
    for k in kararlar:
        if k.konu:
            gruplar.setdefault((k.konu.lower(), k.dugum), []).append(k)
    for (konu, _), ks in gruplar.items():
        for i, x in enumerate(ks):
            for y in ks[i + 1 :]:
                if x.cevap.strip().lower() == y.cevap.strip().lower() or _benzerlik(x.soru, y.soru) < 0.6:
                    continue
                if x.id in y.cevap + y.soru or y.id in x.cevap + x.soru:  # biri ötekine atıf yapıyorsa yerine geçmiştir
                    continue
                # Şablon soru: her iki kayıtta andığı madde / karar kimlikleri farklıysa ayrı iş örneği, çelişki değil
                if _anilan_kimlikler(x) != _anilan_kimlikler(y):
                    continue
                sonuc.append(_b("A", "YÜKSEK", f"{x.id} ile {y.id} aynı konuda ('{konu}') farklı cevap", _karar_kanit(ayar, y)))
    return sonuc


def gecis_b(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Kararın cevabında anılan dosya yolu kodda yok."""
    sonuc = []
    for k in kararlar:
        for yol in _YOL.findall(k.cevap):
            if not (ayar.kod_kok / yol).exists() and not (ayar.kok / yol).exists():
                sonuc.append(_b("B", "ORTA", f"{k.id} var olmayan yolu anıyor: {yol}", _karar_kanit(ayar, k)))
    return sonuc


def gecis_c(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """CLAUDE.md'de anılan yol ya da madde kimliği haritada / diskte yok."""
    dosya = ayar.kod_kok / "CLAUDE.md"
    if not dosya.is_file():
        return []
    sonuc = []
    kodlar = {m.kod for m in h.maddeler.values()}
    for no, satir in enumerate(dosya.read_text(encoding="utf-8").splitlines(), 1):
        for yol in _YOL.findall(satir):
            if not any(c in yol for c in "*<>{}") and not (ayar.kod_kok / yol).exists() and not (ayar.kok / yol).exists():
                sonuc.append(_b("C", "ORTA", f"CLAUDE.md var olmayan yolu anıyor: {yol}", f"CLAUDE.md:{no}"))
        for kod in _MADDE_KOD.findall(satir):
            if kod not in kodlar:
                sonuc.append(_b("C", "ORTA", f"CLAUDE.md haritada olmayan maddeyi anıyor: {kod}", f"CLAUDE.md:{no}"))
    return sonuc


def _bulan(h: Harita, m: Madde) -> Madde | None:
    """`bulundu::` bağının maddesi (düz `mot-bas-37c` ya da `[[… |MOT-BAS-37c]]`)."""
    v = str(m.deger("bulundu") or "").strip()
    w = re.search(r"\|([^\]]+)\]\]", v)
    kimlik = (w[1] if w else (v.split() or [""])[0]).strip("`.,;").lower()
    return h.maddeler.get(kimlik)


def _kaynakli(m: Madde, h: Harita) -> bool:
    """Kendisi, ataları ya da alan notu `kaynak::` taşıyor; motorun hat maddesi (`hat::`) de amacını hattan alır. Yolda
    bulunan madde (`bulundu::`) amacını bulan maddeden alır (MOT-SRG-6): motorun açtığı maddeye kaynak yok denmez."""
    gorulen: set[str] = set()
    x: Madde | None = m
    while x is not None and x.id not in gorulen:
        gorulen.add(x.id)
        if any(y.deger("kaynak") or y.deger("hat") for y in [x, *h.atalar(x)]) or x.alan.on_str("kaynak"):
            return True
        x = _bulan(h, x)
    return False


def gecis_d(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Açık yaprak madde: kendisinde, atalarında ve alan notunda `kaynak::` alanı yok.

    Eksik metaveridir, amaçtan sapma değil: ileti "amaca bağlanmıyor" demez (K-0099).
    """
    return [
        _b("D", "DÜŞÜK", f"{m.kod} kaynak:: yok (amaçtaki cümle yazılmamış)", _madde_kanit(ayar, m))
        for m in _acik_yaprak(h)
        if not _kaynakli(m, h)
    ]


def gecis_e(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Açık yaprak maddenin başlığı ölçülemez sözcük taşıyor ve `(test)` ya da sayı yok."""
    sonuc = []
    for m in _acik_yaprak(h):
        e = _BELIRSIZ.search(m.baslik)
        if e and not _TESTLI.search(m.baslik) and not re.search(r"\d", m.baslik):
            sonuc.append(_b("E", "DÜŞÜK", f"{m.kod} test edilemez kabul: '{e.group(0)}'", _madde_kanit(ayar, m)))
    return sonuc


def _norm(metin: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", metin.lower()).split())


def gecis_f(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """İki açık yaprak madde aynı başlıkta."""
    gorulen: dict[str, Madde] = {}
    sonuc = []
    for m in _acik_yaprak(h):
        a = _norm(m.baslik)
        if len(a) < 12:
            continue
        if a in gorulen:
            sonuc.append(_b("F", "ORTA", f"{m.kod} ile {gorulen[a].kod} aynı başlıkta", _madde_kanit(ayar, m)))
        else:
            gorulen[a] = m
    return sonuc


def gecis_g(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Bağımlılık haritada olmayan maddeyi gösteriyor ya da kendine bağlı."""
    sonuc = []
    for m in h.maddeler.values():
        for d in m.bagimli:
            if d == m.id:
                sonuc.append(_b("G", "KRİTİK", f"{m.kod} kendine bağımlı", _madde_kanit(ayar, m)))
            elif d not in h.maddeler:
                sonuc.append(_b("G", "YÜKSEK", f"{m.kod} olmayan maddeye bağlı: {d}", _madde_kanit(ayar, m)))
    return sonuc


def gecis_h(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Daha erken kilometredeki madde, daha geç kilometredeki maddeye bağımlı."""
    sira = {ad: s for ad, (s, _) in h.kilometre_bilgi().items() if s is not None}
    sonuc = []
    for m in h.maddeler.values():
        km = h.kilometre(m)
        for d in m.bagimli:
            o = h.maddeler.get(d)
            if o is None or km not in sira:
                continue
            ok = h.kilometre(o)
            if ok in sira and sira[ok] > sira[km]:
                ozet = f"{m.kod} ({km}) daha geç kilometredeki {o.kod} ({ok}) maddesine bağlı"
                sonuc.append(_b("H", "YÜKSEK", ozet, _madde_kanit(ayar, m)))
    return sonuc


def gecis_i(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Riskli (proje çapında ve haritada en az 5 kez anılan = yük taşıyan) karar deneme / ölçüm / kanıt izi taşımıyor."""
    sonuc = []
    tum = "\n".join("\n".join(n.satirlar) for n in h.notlar)
    for k in kararlar:
        if k.kapsam not in ("proje", "hepsi") or tum.count(k.id) < RISKLI_ANIM:
            continue
        govde = "\n".join(not_ayristir(k.yol).satirlar)
        if not _DENEME.search(govde):
            sonuc.append(_b("I", "ORTA", f"{k.id} proje çapında ama deneme / ölçüm izi yok", _karar_kanit(ayar, k)))
    return sonuc


# J geçişi (MOT-VRM-5b, R-07): tasarım belgesinin §3 ağacı ve üst Durum satırı ↔ gerçek dizin. Yalnız okur, rapor eder.
TASARIM = "docs/TASARIM.md"
_BOLUM_3 = re.compile(r"^##\s+3\.")
_AGAC_YOL = re.compile(r"(?P<yol>[^\s·]+(?:\s+·\s+[^\s·]+)*)(?:\s{2,}|$)")  # "a.py · b.py   açıklama"
_YOL_GIBI = re.compile(r"[\w.\-*?|/]+")
_YER_TUTUCU = ("<", ">", "{", "}", "…", "...", "\\", ":")
_DURUM = re.compile(r"^-\s+\*\*Durum[^*]*\*\*")
_DIZIN_YOL = re.compile(r"`((?:[\w.\-]+/)+)`")
_KOD_YOK = re.compile(r"\b(?:henüz\s+)?kod\s+(?:yok|yazılmadı)\b|\byalnız\s+tasarım\b", re.IGNORECASE)
_KOD_UZANTI = {".py", ".js", ".ts", ".go", ".rs", ".java", ".c", ".cpp", ".cs", ".kt", ".swift", ".rb", ".php"}
_ATLA_DIZIN = {"node_modules", "__pycache__", "venv", "vendor", "tests", "test"}


def _agac_blogu(satirlar: list[str]) -> list[tuple[int, str]]:
    """§3 bölümündeki ilk dilsiz kod bloğu (```); (1 tabanlı satır no, satır). Dilli blok (```toml) örnektir, atlanır."""
    bolum = False
    blok: list[tuple[int, str]] | None = None
    for no, satir in enumerate(satirlar, 1):
        if satir.startswith("## "):
            if bolum:
                break
            bolum = bool(_BOLUM_3.match(satir))
            continue
        if not bolum:
            continue
        if blok is None:
            if satir.strip() == "```":
                blok = []
            continue
        if satir.strip().startswith("```"):
            return blok
        blok.append((no, satir))
    return []


def _acilim(yol: str) -> list[str]:
    """`a/b|c/` → [`a/b/`, `a/c/`]: kesim içi seçenekler açılır."""
    sonuc = [""]
    for parca in yol.split("/"):
        sonuc = [s + p for s in sonuc for p in parca.split("|")]
        sonuc = [s + "/" for s in sonuc]
    return [s[:-1] for s in sonuc]  # son eklenen "/" yolun kendisinde yoktu


def _var_mi(kok: Path, yol: str) -> bool:
    ad = yol.rstrip("/")
    if any(c in ad for c in "*?"):
        return any(kok.glob(ad))
    hedef = kok / ad
    return hedef.is_dir() if yol.endswith("/") else hedef.exists()


def agac_yollari(satirlar: list[str]) -> list[tuple[int, str]]:
    """§3 ağacının ilk sütunundaki yollar (satır no, yol). Kök satırı (girintisiz), açıklama devamı (açıklama sütununa
    girintili), yer tutucu (`<…>`, `{…}`, `…`, mutlak yol) ve yol olmayan sözcük alınmaz; alt girinti üst dizine eklenir."""
    sonuc: list[tuple[int, str]] = []
    ust: list[tuple[int, str]] = []  # (girinti, dizin)
    aciklama_sutunu = -1
    for no, satir in _agac_blogu(satirlar):
        govde = satir.lstrip()
        girinti = len(satir) - len(govde)
        if not govde or girinti == 0:
            continue
        if aciklama_sutunu >= 0 and girinti >= aciklama_sutunu - 2:
            continue  # önceki satırın açıklaması sürüyor
        e = _AGAC_YOL.match(govde)
        if e is None:
            continue
        aciklama_sutunu = girinti + e.end() if e.end() < len(govde) else -1
        while ust and ust[-1][0] >= girinti:
            ust.pop()
        onek = ust[-1][1] if ust else ""
        for parca in e["yol"].split("·"):
            yol = parca.strip()
            if any(t in yol for t in _YER_TUTUCU) or not _YOL_GIBI.fullmatch(yol) or ("/" not in yol and "." not in yol):
                continue
            sonuc += [(no, onek + y) for y in _acilim(yol)]
        if e["yol"].endswith("/") and "·" not in e["yol"] and "|" not in e["yol"]:
            ust.append((girinti, onek + e["yol"]))
    return sonuc


def _durum_satirlari(satirlar: list[str]) -> list[tuple[int, str]]:
    """İlk `## ` başlığından önceki `- **Durum:**` maddesi ve girintili devam satırları."""
    sonuc: list[tuple[int, str]] = []
    for no, satir in enumerate(satirlar, 1):
        if satir.startswith("## "):
            break
        if sonuc:
            if satir.startswith((" ", "\t")) and satir.strip() and not satir.lstrip().startswith("- "):
                sonuc.append((no, satir))
                continue
            break
        if _DURUM.match(satir):
            sonuc.append((no, satir))
    return sonuc


def _kod_var(kok: Path) -> bool:
    """Kökte (gizli, bağımlılık ve test dizinleri dışında) en az bir kaynak kod dosyası var mı; ilkinde durur."""
    for _dizin, altlar, dosyalar in os.walk(kok):
        altlar[:] = [a for a in altlar if not a.startswith(".") and a not in _ATLA_DIZIN]
        if any(Path(d).suffix in _KOD_UZANTI for d in dosyalar):
            return True
    return False


def gecis_j(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Tasarım belgesi §3 ağacında ya da Durum satırında anılan yol diskte yok; Durum 'kod yok' derken kod var."""
    dosya = ayar.kod_kok / TASARIM
    if not dosya.is_file():
        return []
    satirlar = dosya.read_text(encoding="utf-8").splitlines()
    sonuc = []
    for no, yol in agac_yollari(satirlar):
        if not _var_mi(ayar.kod_kok, yol) and not _var_mi(ayar.kok, yol):
            sonuc.append(_b("J", "ORTA", f"TASARIM §3 ağacı var olmayan yolu anıyor: {yol}", f"{TASARIM}:{no}"))
    for no, satir in _durum_satirlari(satirlar):
        for yol in _YOL.findall(satir) + _DIZIN_YOL.findall(satir):
            if not any(c in yol for c in "*<>{}") and not _var_mi(ayar.kod_kok, yol) and not _var_mi(ayar.kok, yol):
                sonuc.append(_b("J", "ORTA", f"TASARIM Durum satırı var olmayan yolu anıyor: {yol}", f"{TASARIM}:{no}"))
        e = _KOD_YOK.search(satir)
        if e and _kod_var(ayar.kod_kok):
            sonuc.append(_b("J", "ORTA", f"TASARIM Durum satırı '{e.group(0)}' diyor ama kaynak kod var", f"{TASARIM}:{no}"))
    return sonuc


def gecis_k(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Çürümüş varsayıma dayanan karar ya da madde (MOT-SRG-11b, F-0047): varsayım kaydında `curudu` olan her varsayımın
    dayananı yeniden sorgulanır. Yerine geçilmiş karar ve bulunamayan dayanan atlanır."""
    from . import varsayim

    sonuc = []
    eski = sorgu_paket.yerine_gecilen(kararlar)
    karar = {k.id: k for k in kararlar}
    for v, d in varsayim.curuyen_dayananlar(ayar):
        if d in eski:
            continue
        if d in karar:
            kanit = _karar_kanit(ayar, karar[d])
        elif d.lower() in h.maddeler:
            kanit = _madde_kanit(ayar, h.maddeler[d.lower()])
        else:
            continue
        sonuc.append(_b("K", "YÜKSEK", f"{d} çürüyen varsayıma dayanıyor: {v.id} {v.metin[:80]}", kanit))
    return sonuc


def _madde_kokleri(m: Madde) -> set[str]:
    return metin.kokler(" ".join([m.baslik, *m.alanlar.get("sade", [])]))


def _not_giris_kokleri(n: Not) -> set[str]:
    """Alan notunun adı ve ilk maddeden önceki düz yazısı (amaç)."""
    son = min((m.satir for m in n.maddeler), default=len(n.satirlar))
    return metin.kokler(" ".join([n.baslik, *n.satirlar[n.govde_basi : son]]))


def _aday_motor(ayar: Ayar, yazi: str) -> str | None:
    """Metinde tek bir başka motorun adı / takması geçiyorsa adı. Bozuk `[[motor]]` ayarı taramayı durdurmaz."""
    try:
        d = proje.coz(ayar, yazi)
    except YhHata:
        return None
    if "motor" not in d or Path(d["kok"]).resolve() in (ayar.kok.resolve(), ayar.kod_kok.resolve()):
        return None
    return str(d["motor"])


def gecis_l(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Yanlış yer (MOT-DZN-3a): açık yaprak maddenin başlık + `sade::` metni başka bir alanla belirgin daha çok eşleşiyor,
    ya da kendi alanıyla zayıf eşleşirken metinde başka bir motor geçiyor. Özet aday yeri ve puanları taşır.

    Puan: maddenin köklerinden alanda (adı, amacı, öteki maddeleri) geçenlerin ağırlıklı oranı; çok alanda geçen kök
    az ağırlık alır.
    """
    gruplar: dict[str, list[Not]] = {}  # aynı kodlu notlar (devam notu) tek alandır
    for n in h.notlar:
        gruplar.setdefault(n.kod or str(n.yol), []).append(n)
    alan_adi = list(gruplar)
    sira = {n.yol: i for i, ns in enumerate(gruplar.values()) for n in ns}
    giris = [set().union(*map(_not_giris_kokleri, ns)) for ns in gruplar.values()]
    sayac = [Counter(k for n in ns for m in n.maddeler for k in _madde_kokleri(m)) for ns in gruplar.values()]
    # büyük alanda tek tük geçen sözcük alanın konusu sayılmaz: büyük alan her metni karşılamasın
    esik = [1 + sum(len(n.maddeler) for n in ns) // L_BUYUK for ns in gruplar.values()]
    profil = [g | {k for k, n in c.items() if n >= e} for g, c, e in zip(giris, sayac, esik, strict=True)]
    yayginlik = Counter(k for p in profil for k in p)
    sonuc = []
    for m in _acik_yaprak(h):
        sozcukler = _madde_kokleri(m)
        if len(sozcukler) < L_ORTAK:
            continue
        agirlik = {k: 1 / max(1, yayginlik[k]) for k in sozcukler}
        toplam = sum(agirlik.values())
        ben = sira[m.alan.yol]
        # maddenin kendi sözcükleri kendi alanına puan yazmaz; üst maddelerinin sözcükleri yazar
        kendi_profil = giris[ben] | {k for k in sozcukler if sayac[ben][k] - 1 >= esik[ben]}
        kendi_profil = kendi_profil.union(*map(_madde_kokleri, h.atalar(m)))
        kendi = sum(agirlik[k] for k in sozcukler & kendi_profil) / toplam
        adaylar = [
            (sum(agirlik[k] for k in sozcukler & p) / toplam, i)
            for i, p in enumerate(profil)
            if i != ben and len(sozcukler & p) >= L_ORTAK
        ]
        puan, i = max(adaylar, key=lambda a: (a[0], -a[1]), default=(0.0, -1))
        motor = _aday_motor(ayar, " ".join([m.baslik, *m.alanlar.get("sade", [])]))
        if motor and kendi < L_ESIK:
            ozet = f"{m.kod} yanlış yerde olabilir: aday motor {motor} (adı metinde; kendi alanı puanı {kendi:.2f})"
        elif puan >= L_ESIK and puan - kendi >= L_FARK:
            ad = alan_adi[i] if gruplar[alan_adi[i]][0].kod else gruplar[alan_adi[i]][0].baslik
            ozet = f"{m.kod} yanlış yerde olabilir: aday alan {ad} (puan {puan:.2f}, kendi {kendi:.2f})"
        else:
            continue
        sonuc.append(_b("L", "DÜŞÜK", ozet, _madde_kanit(ayar, m)))
    return sonuc


def _numara_sirasi(numara: str) -> list[tuple[int, int, str]]:
    """Doğal sıra anahtarı: 2 < 10, 1 < 1a < 1b."""
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.findall(r"\d+|[^\W\d_]+", numara)]


def _beklenenler(h: Harita, m: Madde) -> set[str]:
    """m başlamadan bitmesi gereken maddeler: kendisinin ve atalarının bağımlılıkları, zincirleme (üst maddeye bağ
    alt maddelerini de bekletir)."""
    gorulen: set[str] = set()
    yigin = [d for x in (m, *h.atalar(m)) for d in x.bagimli]
    while yigin:
        o = h.maddeler.get(yigin.pop())
        if o is None or o.id in gorulen:
            continue
        gorulen.add(o.id)
        yigin += [c.id for c in o.cocuklar]
        yigin += [d for x in (o, *h.atalar(o)) for d in x.bagimli]
    return gorulen


def _bagsiz_ortak_dosya(ayar: Ayar, h: Harita) -> list[dict[str, Any]]:
    """Aynı dosyaya yazacak, aralarında doğrudan ya da dolaylı bağ olmayan açık yapraklar. Madde başına tek bulgu:
    çift sayısı kadar bulgu listeyi boğar. `[paralel] ortak` dosyaları ve havuzdaki (dondurulmuş) maddeler sayılmaz."""
    atla = {p.replace("\\", "/").strip("/").lstrip("./") for p in sahiplik.ortak_dosyalar(ayar)}
    onceki: list[tuple[Madde, list[str], set[str]]] = []
    sonuc = []
    for m in _acik_yaprak(h):
        yollar = [p for p in sira.dosyalar(m) if p.strip("/").lstrip("./") not in atla]
        if not yollar or sira.havuzda(h, m):
            continue
        bekler = _beklenenler(h, m)
        cakisan = []
        for x, x_yollar, x_bekler in onceki:
            yol = sahiplik._ortak_yol(yollar, x_yollar)
            if yol and x.id not in bekler and m.id not in x_bekler:
                cakisan.append((x, yol))
        onceki.append((m, yollar, bekler))
        if cakisan:
            x, yol = cakisan[0]
            fazla = f" (+{len(cakisan) - 1} madde daha)" if len(cakisan) > 1 else ""
            ozet = f"{m.kod} sırasız olabilir: {x.kod} ile aynı dosya ({yol}), aralarında bağ yok{fazla}"
            sonuc.append(_b("M", "DÜŞÜK", ozet, _madde_kanit(ayar, m)))
    return sonuc


def gecis_m(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Sıra (MOT-DZN-3b): açık maddenin `[-]` maddeye bağı; aynı üst altındaki açık maddelerde numara sırasına ters
    bağ; ortak `dosyalar::` yolu olup aralarında bağ olmayan açık maddeler. Havuzdaki madde iki tarafta da atlanır
    (iptal hedefli bağda yalnız bağlı madde)."""
    sonuc = []
    for m in h.maddeler.values():
        if h.etkin(m) in (*BITMIS, "-") or sira.havuzda(h, m):
            continue
        for d in m.bagimli:
            o = h.maddeler.get(d)
            if o is None or o is m:  # G geçişinin işi
                continue
            durum = h.etkin(o)
            if durum == "-":
                yeni = o.deger("tasindi")
                ek = f" (taşınmış: {yeni})" if yeni else ""
                sonuc.append(_b("M", "ORTA", f"{m.kod} iptal edilmiş {o.kod} maddesine bağlı{ek}", _madde_kanit(ayar, m)))
            elif (
                durum not in BITMIS
                and not sira.havuzda(h, o)
                and o.alan is m.alan
                and o.ust is m.ust
                and m.numara
                and _numara_sirasi(o.numara) > _numara_sirasi(m.numara)
            ):
                ozet = f"{m.kod} numara sırasına ters bağlı: sonraki numaralı {o.kod} maddesini bekliyor"
                sonuc.append(_b("M", "DÜŞÜK", ozet, _madde_kanit(ayar, m)))
    return sonuc + _bagsiz_ortak_dosya(ayar, h)


def _son_dokunus(ayar: Ayar) -> dict[str, datetime]:
    """Madde kimliği → günlükteki (arşivle) en yeni olayının zamanı."""
    son: dict[str, datetime] = {}
    for k in olay.oku(ayar.durum_dizini):
        try:
            zaman = datetime.fromisoformat(str(k.get("zaman"))).astimezone()
        except ValueError:
            continue
        kimlikler = [k.get("id")]
        if k.get("olay") == "fikir_yerlesti":  # yerleştirme maddeleri açar
            kimlikler += k.get("maddeler") or []
        for i in kimlikler:
            if isinstance(i, str) and (i.lower() not in son or zaman > son[i.lower()]):
                son[i.lower()] = zaman
    return son


def gecis_n(ayar: Ayar, h: Harita, kararlar: list[bilgi.Karar]) -> list[dict[str, Any]]:
    """Gereklilik (MOT-DZN-3c): amaçsız (D ölçütü), kilometre taşı olmayan ve en az `N_GUN` gündür olayı olmayan açık
    yaprak için havuz önerisi. Günlükte hiç izi olmayan maddenin yaşı bilinmez: bulgu verilmez."""
    adaylar = [m for m in _acik_yaprak(h) if not _kaynakli(m, h) and not h.kilometre(m)]
    if not adaylar:
        return []
    son = _son_dokunus(ayar)
    simdi = datetime.now().astimezone()
    sonuc = []
    for m in adaylar:
        zaman = son.get(m.id.lower())
        if zaman is None or (simdi - zaman).days < N_GUN:
            continue
        gun = (simdi - zaman).days
        ozet = f"{m.kod} gereksiz olabilir: amaçsız, kilometre taşı yok, {gun} gündür dokunulmamış; havuza alınsın mı?"
        sonuc.append(_b("N", "DÜŞÜK", ozet, _madde_kanit(ayar, m)))
    return sonuc


GECIS_FONKSIYONLARI = (gecis_a, gecis_b, gecis_c, gecis_d, gecis_e, gecis_f, gecis_g, gecis_h, gecis_i, gecis_j, gecis_k)
DUZEN_FONKSIYONLARI = (gecis_l, gecis_m, gecis_n)


def tara(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """11 geçiş + düzen geçişleri. {bulgular (≤ 50, önem sıralı), toplam, tasan, sayim {geçiş: n}}; kanıtsız atılır."""
    kararlar = bilgi.kararlar(ayar)
    tum: list[dict[str, Any]] = []
    sayim: dict[str, int] = {}
    for harf, f in zip(GECISLER, GECIS_FONKSIYONLARI, strict=True):
        bul = [b for b in f(ayar, h, kararlar) if sorgu_paket.kanit_gecerli(ayar, b["kanit"])]
        sayim[harf] = len(bul)
        tum += bul
    for harf, f in zip(DUZEN_GECISLERI, DUZEN_FONKSIYONLARI, strict=True):
        bul = [b for b in f(ayar, h, kararlar) if sorgu_paket.kanit_gecerli(ayar, b["kanit"])]
        if bul:
            sayim[harf] = len(bul)
            tum += bul
    havuzluk = {b["kanit"] for b in tum if b["gecis"] == "N"}  # N, aynı maddenin D bulgusunu kapsar
    if havuzluk:
        tum = [b for b in tum if b["gecis"] != "D" or b["kanit"] not in havuzluk]
        sayim["D"] = sum(b["gecis"] == "D" for b in tum)
    derece ={o: i for i, o in enumerate(sorgu_paket.ONEMLER)}
    tum.sort(key=lambda b: (derece[b["onem"]], b["gecis"], b["kanit"], b["ozet"]))
    secilen = tum[:EN_COK]
    for b in secilen:
        b["mercek"] = "motor"
    return {"bulgular": secilen, "toplam": len(tum), "tasan": max(0, len(tum) - EN_COK), "sayim": sayim}


def calistir(ayar: Ayar, h: Harita) -> tuple[dict[str, Any], str]:
    """Tara, `_durum/sorgu.json` motor bulgularını yenile (ajan bulguları kalır), sorgu olayı yaz; (sonuç, metin)."""
    from . import sorgu
    from .sorgu_uygula import durumu_tasi

    s = tara(ayar, h)
    veri = sorgu.oku(ayar)
    kalan = [b for b in veri.get("bulgular", []) if b.get("mercek") != "motor"]
    durumu_tasi(veri.get("bulgular", []), s["bulgular"])  # MOT-SRG-5: cevaplı bulgu yeniden sorulmaz
    veri["bulgular"] = kalan + s["bulgular"]
    veri["motor"] = {"zaman": olay.simdi(), "toplam": s["toplam"], "tasan": s["tasan"], "sayim": s["sayim"]}
    sorgu.taban_yaz(ayar, h, veri)
    sorgu.yaz(ayar, veri)
    olay.yaz(ayar.durum_dizini, "sorgu", eylem="tara", toplam=s["toplam"], tasan=s["tasan"], sayim=s["sayim"])
    satir = [f"sorgula tara: {s['toplam']} bulgu" + (f" (ilk {EN_COK} kayıtta, taşan {s['tasan']})" if s["tasan"] else "")]
    adlar = {**GECISLER, **DUZEN_GECISLERI}
    satir += [f"  {harf} {ad}: {s['sayim'][harf]}" for harf, ad in adlar.items() if harf in s["sayim"]]
    satir += [f"- {b['onem']} [{b['gecis']}] {b['ozet']} ({b['kanit']})" for b in s["bulgular"][:10]]
    if len(s["bulgular"]) > 10:
        satir.append(f"  … {len(s['bulgular']) - 10} bulgu daha: yh sorgula durum, _durum/sorgu.json")
    return s, "\n".join(satir)
