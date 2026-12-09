"""Dosya tahmini ve geriye dönük ölçüm (MOT-KOS-68a, F-0052): her madde hangi dosyalara dokunacak.

Paralel koşunun çakışma kuralı (MOT-KOS-67b) `dosyalar::` bilgisine bakar; çoğu maddede yok. Bu modül eksik olanlar için
üç sinyalden tahmin üretir ve `_durum/dosya_tahmin.json`'a yazar (notlara YAZMAZ; kesin liste `dosyalar::`):

- metin: başlık, kabul, sade içindeki yollar ve izlenen dosya adları (`sahiplik` → `sahiplik.py`);
- komut: metindeki `yh <komut>` → `cli.py` ve aynı adlı modül;
- kardeş geçmişi: aynı üst maddenin (yoksa aynı alanın) kardeşlerinin commit dosyaları.

`yh dosyalar tahmin` yalnız söyler; `--uygula` json'u yazar. `--olc` yalnız önceden bitmiş maddelerle ölçer: tahmin her
maddenin ilk commit'inden ÖNCEKİ geçmişle yapılır (sonrası sayılmaz); kapsama (gerçek dosyaların yakalanan oranı, medyan),
çakışma yakalama (gerçekten ortak dosya olan çiftlerden tahminin de ortak bulduğu) ve yanlış alarm (gerçekte ortak
olmayan çiftlerden tahminin ortak saydığı) verir. Gerçek dosya kümesine `tests/` girmez: yeni test dosyası maddeye özeldir,
çakışma doğurmaz.
"""

from __future__ import annotations

import json
import random
import re
import statistics
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from .ayar import Ayar
from .bicim import BITMIS, Madde
from .git import _git
from .harita import Harita
from .hata import YhHata
from .sira import dosyalar as _kesin

CIKTI = "dosya_tahmin.json"
KOD_DESEN = re.compile(r"\b([A-ZÇĞİÖŞÜ]{2,4}-[A-ZÇĞİÖŞÜ]{2,4}-\d+[a-z]?)\b")
YOL_DESEN = re.compile(r"[\w./-]+\.(?:py|md|toml|json|html|js|ts|sh|cfg|yml|yaml)\b")
KOMUT_DESEN = re.compile(r"\byh ([a-zçğıöşü]+)")
SOZ_DESEN = re.compile(r"[a-zçğıöşü_]{4,}")
HARIC_ON = ("yol-haritasi/", ".claude/")
HARIC_AD = frozenset({"README.md", "CHANGELOG.md"})
AGIRLIK = {"metin": 3.0, "komut": 2.0, "kardes": 1.5}
ESIK = 1.0
EN_COK = 6
OLC_CIFT = 3000


def _yol_uygun(y: str) -> bool:
    return not y.startswith(HARIC_ON) and PurePosixPath(y).name not in HARIC_AD


@dataclass
class Gecmis:
    """Madde kodu → (ilk commit sırası, dosyalar). Sıra eskiden yeniye artar."""

    dosyalar: dict[str, set[str]] = field(default_factory=dict)
    ilk: dict[str, int] = field(default_factory=dict)


GERCEK = "dosya_gercek.json"
SONRA = 10**9  # yalnız kayıtta olan (git konusunda kodu olmayan) madde: ölçümde "sonra" sayılır


def gercek_oku(ayar: Ayar) -> dict[str, list[str]]:
    """Biten maddelerin kayda geçen gerçek commit dosyaları (`_durum/dosya_gercek.json`); bozuk / yoksa boş."""
    try:
        v = json.loads((ayar.durum_dizini / GERCEK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: [y for y in d if isinstance(y, str)] for k, d in v.items() if isinstance(d, list)} if isinstance(v, dict) else {}


def tahmin_oku(ayar: Ayar) -> dict[str, list[str]]:
    """Seçim tahmini (`_durum/dosya_tahmin.json`): madde kodu → tahmini dosyalar; bozuk / yoksa boş (MOT-KOS-76a)."""
    try:
        v = json.loads((ayar.durum_dizini / CIKTI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(v, dict):
        return {}
    return {str(k): [str(y) for y in d if str(y).strip()] for k, d in v.items() if isinstance(d, list)}


def kaydet_gercek(ayar: Ayar, kod: str, yollar: list[str]) -> list[str]:
    """Biten işin commit dosyalarını kayda geçir (kardeş tahminini besler). `yh` harita klasörü ve README hariç; kayıt birikir."""
    temiz = sorted({y.replace("\\", "/") for y in yollar if y and _yol_uygun(y.replace("\\", "/"))})
    if not temiz:
        return []
    kayit = gercek_oku(ayar)
    kayit[kod.upper()] = sorted(set(kayit.get(kod.upper(), [])) | set(temiz))
    yol = ayar.durum_dizini / GERCEK
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(kayit, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return temiz


def ipucu(ayar: Ayar, h: Harita, m: Madde) -> str | None:
    """Dosya listesi (`dosyalar::`) olmayan madde için tek satır: tahmin varsa onu söyler. Listesi varsa None."""
    if _kesin(m):
        return None
    y = _en_iyi(tahmin_et(m, h, izlenen(ayar), gecmis_oku(ayar)))
    if y:
        return f"dosya listesi yok, tahmin: {', '.join(y)} (kesin liste: --dosyalar '<yol,yol>')"
    return "dosya listesi yok, tahmin de çıkmadı (--dosyalar '<yol,yol>' ver)"


def gecmis_oku(ayar: Ayar) -> Gecmis:
    g = _git_gecmisi(ayar)
    for k, yollar in gercek_oku(ayar).items():
        g.dosyalar.setdefault(k, set()).update(y for y in yollar if _yol_uygun(y))
        g.ilk.setdefault(k, SONRA)
    return g


def _git_gecmisi(ayar: Ayar) -> Gecmis:
    c = _git(ayar.kod_kok, "-c", "core.quotePath=false", "log", "--reverse", "--format=%x00%s", "--name-only")
    g = Gecmis()
    if not c:
        return g
    for sira, blok in enumerate(c.split("\0")):
        satirlar = blok.split("\n")
        if not satirlar or not satirlar[0].strip():
            continue
        kodlar = {k.upper() for k in KOD_DESEN.findall(satirlar[0])}
        yollar = {y.strip() for y in satirlar[1:] if y.strip() and _yol_uygun(y.strip())}
        if not kodlar or not yollar:
            continue
        for k in kodlar:
            g.dosyalar.setdefault(k, set()).update(yollar)
            g.ilk.setdefault(k, sira)
    return g


def izlenen(ayar: Ayar) -> list[str]:
    c = _git(ayar.kod_kok, "-c", "core.quotePath=false", "ls-files")
    return [y for y in (c or "").splitlines() if y and _yol_uygun(y)]


def _metin(m: Madde) -> str:
    parca = [m.baslik]
    for ad in ("kabul", "sade"):
        parca += m.alanlar.get(ad, [])
    return " ".join(parca)


def _ad_haritasi(dosyalar: list[str]) -> dict[str, list[str]]:
    """Dosya adı gövdesi (uzantısız, küçük harf, 4+ harf) → yollar. Testler ve belgeler adla eşlenmez."""
    s: dict[str, list[str]] = {}
    for y in dosyalar:
        p = PurePosixPath(y)
        if p.suffix != ".py" or p.parts[0] == "tests" or p.name.startswith("__"):
            continue
        if len(p.stem) >= 4:
            s.setdefault(p.stem.lower(), []).append(y)
    return s


def kardesler(h: Harita, m: Madde) -> list[Madde]:
    if m.ust is not None:
        return [x for x in m.ust.cocuklar if x is not m]
    return [x for x in m.alan.maddeler if x is not m and x.ust is None and x.girinti == m.girinti]


def tahmin_et(
    m: Madde,
    h: Harita,
    dosyalar: list[str],
    gecmis: Gecmis,
    sinir: int | None = None,
) -> dict[str, tuple[float, list[str]]]:
    """Dosya → (puan, sinyaller). `sinir`: yalnız bu sıradan önceki commit'ler sayılır (ölçümde sonrası görülmez)."""
    puan: dict[str, float] = {}
    neden: dict[str, set[str]] = {}

    def ekle(y: str, sinyal: str, katsayi: float = 1.0) -> None:
        puan[y] = puan.get(y, 0.0) + AGIRLIK[sinyal] * katsayi
        neden.setdefault(y, set()).add(sinyal)

    var = set(dosyalar)
    metin = _metin(m)
    for y in YOL_DESEN.findall(metin):
        y = y.lstrip("./")
        for d in var:
            if d == y or d.endswith("/" + y):
                ekle(d, "metin")
    adlar = _ad_haritasi(dosyalar)
    sozler = set(SOZ_DESEN.findall(metin.lower()))
    for s in sozler:
        yollar = adlar.get(s, [])
        if 0 < len(yollar) <= 2:
            for y in yollar:
                ekle(y, "metin")
    for k in set(KOMUT_DESEN.findall(metin.lower())):
        if "motor/yolharitasi/cli.py" in var:
            ekle("motor/yolharitasi/cli.py", "komut")
        for y in adlar.get(k, []):
            ekle(y, "komut")
    kardes = kardesler(h, m)
    for x in kardes:
        k = x.kod.upper()
        if k == m.kod.upper() or k not in gecmis.dosyalar:
            continue
        if sinir is not None and gecmis.ilk.get(k, 0) >= sinir:
            continue
        for y in gecmis.dosyalar[k]:
            if y in var:
                ekle(y, "kardes", 1.0 / max(1, len(gecmis.dosyalar[k])) ** 0.5)
    return {y: (p, sorted(neden[y])) for y, p in puan.items() if p >= ESIK}


def _en_iyi(t: dict[str, tuple[float, list[str]]]) -> list[str]:
    return [y for y, _ in sorted(t.items(), key=lambda kv: (-kv[1][0], kv[0]))[:EN_COK]]


def hazirlar(h: Harita) -> list[Madde]:
    """Kesin `dosyalar::` yazılmamış açık yapraklar."""
    return [m for m in h.maddeler.values() if m.yaprak and m.kutu not in BITMIS and not _kesin(m)]


def uret(ayar: Ayar, h: Harita) -> dict[str, list[str]]:
    d = izlenen(ayar)
    g = gecmis_oku(ayar)
    sonuc: dict[str, list[str]] = {}
    for m in hazirlar(h):
        y = _en_iyi(tahmin_et(m, h, d, g))
        if y:
            sonuc[m.kod] = y
    return sonuc


def olc(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Geriye dönük ölçüm: yalnız önceden bitenler, her biri kendi ilk commit'inden önceki geçmişle tahmin edilir."""
    d = izlenen(ayar)
    g = gecmis_oku(ayar)
    var = set(d)
    gercek: dict[str, set[str]] = {}
    tahmini: dict[str, set[str]] = {}
    for m in h.maddeler.values():
        k = m.kod.upper()
        if m.kutu not in BITMIS or not m.yaprak or k not in g.dosyalar:
            continue
        gd = {y for y in g.dosyalar[k] if y in var and not y.startswith("tests/")}
        if not gd:
            continue
        gercek[k] = gd
        tahmini[k] = set(_en_iyi(tahmin_et(m, h, d, g, sinir=g.ilk[k])))
    kodlar = sorted(gercek)
    kapsama = [len(tahmini[k] & gercek[k]) / len(gercek[k]) for k in kodlar]
    bos = sum(1 for k in kodlar if not tahmini[k])
    ciftler = [(a, b) for i, a in enumerate(kodlar) for b in kodlar[i + 1 :]]
    if len(ciftler) > OLC_CIFT:
        ciftler = random.Random(52).sample(ciftler, OLC_CIFT)
    gercek_ortak = yakalanan = ortaksiz = yanlis = 0
    for a, b in ciftler:
        if gercek[a] & gercek[b]:
            gercek_ortak += 1
            yakalanan += bool(tahmini[a] & tahmini[b])
        else:
            ortaksiz += 1
            yanlis += bool(tahmini[a] & tahmini[b])
    return {
        "madde": len(kodlar),
        "kapsama_medyan": round(statistics.median(kapsama), 2) if kapsama else 0.0,
        "kapsama_ortalama": round(statistics.fmean(kapsama), 2) if kapsama else 0.0,
        "tahminsiz": bos,
        "cift": len(ciftler),
        "gercek_ortak": gercek_ortak,
        "yakalanan": yakalanan,
        "ortaksiz": ortaksiz,
        "yanlis_alarm": yanlis,
    }


def olc_metni(r: dict[str, Any]) -> str:
    if not r["madde"]:
        return "ölçüm: geçmişte dosyası bilinen biten madde yok"
    return (
        f"ölçüm — {r['madde']} biten madde (yalnız önceki geçmişle tahmin): "
        f"kapsama medyan {r['kapsama_medyan']} (ortalama {r['kapsama_ortalama']}), tahminsiz {r['tahminsiz']}; "
        f"{r['cift']} çift: çakışma yakalama {r['yakalanan']}/{r['gercek_ortak']}, "
        f"yanlış alarm {r['yanlis_alarm']}/{r['ortaksiz']}"
    )


def calistir(ayar: Ayar, uygula_: bool, olc_: bool) -> str:
    h = Harita.yukle(ayar)
    if olc_:
        r = plan_isabeti(ayar, h)
        metin = olc_metni(olc(ayar, h)) + "\n" + isabet_metni(r)
        if uygula_ and (ad := isabet_dersi(ayar, r)):
            metin += f"\nders yazıldı: {ad}"
        return metin
    s = uret(ayar, h)
    from .dosya_ajan import ajan_tahmini  # MOT-KOS-76b: ucuz ajanın yanıtı sezgiyi ezer, yeniden üretimde kaybolmaz

    acik = {m.kod.upper() for m in hazirlar(h)}
    s.update({k: y for k, y in ajan_tahmini(ayar).items() if k in acik})
    satirlar = [f"dosya tahmini: {len(s)} açık madde için (dosyalar:: yazılı olmayanlar)"]
    for k in sorted(s)[:15]:
        satirlar.append(f"- {k}: {', '.join(s[k])}")
    if len(s) > 15:
        satirlar.append(f"- … +{len(s) - 15}")
    if uygula_:
        yol = ayar.durum_dizini / CIKTI
        try:
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_text(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        except OSError as e:
            raise YhHata(f"{CIKTI} yazılamadı: {e}") from e
        satirlar.append(f"yazıldı: {yol.name} (notlara yazılmadı)")
    else:
        satirlar.append(f"yazılmadı: --uygula ile _durum/{CIKTI}")
    return "\n".join(satirlar)


ISABET_ESIK = 0.5  # MOT-BAS-113a: plan kapsaması bunun altındaysa "düşük"
ISABET_EN_AZ = 5  # bu kadar ölçülebilir madde yoksa ders önerilmez (gürültü)
ISABET_DERS = "Plan dosya listesi gerçek commit dosyalarını tutmuyor"


def _plan_kumesi(m: Madde) -> set[str]:
    return {y for y in _kesin(m) if _yol_uygun(y) and not y.startswith("tests/")}


def plan_isabeti(ayar: Ayar, h: Harita) -> dict[str, Any]:
    """Plan isabeti (MOT-BAS-113a, F-0054): biten maddelerde `dosyalar::` (plan) ile gerçek commit dosyaları kıyası.

    `tests/` iki yanda da sayılmaz. kapsama = gerçek dosyaların planda yazılı oranı; isabet = plandaki dosyaların gerçekten
    dokunulan oranı. Kapsaması `ISABET_ESIK` altındaki maddeler `dusuk`; medyan eşik altındaysa `ders_gerekli`."""
    g = gecmis_oku(ayar)
    satir: list[dict[str, Any]] = []
    for m in h.maddeler.values():
        k = m.kod.upper()
        if m.kutu not in BITMIS or not m.yaprak:
            continue
        plan = _plan_kumesi(m)
        gercek = {y for y in g.dosyalar.get(k, set()) if not y.startswith("tests/")}
        if not plan or not gercek:
            continue
        ortak = plan & gercek
        satir.append(
            {
                "kod": k,
                "kapsama": round(len(ortak) / len(gercek), 2),
                "isabet": round(len(ortak) / len(plan), 2),
                "eksik": sorted(gercek - plan),
                "fazla": sorted(plan - gercek),
            }
        )
    satir.sort(key=lambda s: s["kod"])
    kap = [s["kapsama"] for s in satir]
    isa = [s["isabet"] for s in satir]
    dusuk = [s for s in satir if s["kapsama"] < ISABET_ESIK]
    medyan = round(statistics.median(kap), 2) if kap else 0.0
    return {
        "madde": len(satir),
        "kapsama_medyan": medyan,
        "isabet_medyan": round(statistics.median(isa), 2) if isa else 0.0,
        "dusuk": dusuk,
        "ders_gerekli": len(satir) >= ISABET_EN_AZ and medyan < ISABET_ESIK,
        "maddeler": satir,
    }


def isabet_metni(r: dict[str, Any]) -> str:
    if not r["madde"]:
        return "plan isabeti: dosya listesi yazılı ve commit'i bilinen biten madde yok"
    st = [
        f"plan isabeti — {r['madde']} biten madde: kapsama medyan {r['kapsama_medyan']}, "
        f"isabet medyan {r['isabet_medyan']}; düşük (<{ISABET_ESIK}) {len(r['dusuk'])}"
    ]
    for s in r["dusuk"][:5]:
        eksik = ", ".join(s["eksik"][:3]) + (" …" if len(s["eksik"]) > 3 else "")
        st.append(f"- {s['kod']}: kapsama {s['kapsama']}, planda yok: {eksik}")
    if r["ders_gerekli"]:
        st.append("plan isabeti düşük: ders önerilir (--olc --uygula yazar)")
    return "\n".join(st)


def isabet_dersi(ayar: Ayar, r: dict[str, Any]) -> str | None:
    """İsabet düşükse projenin hafızasına ders yazar; zaten varsa ya da gerekmiyorsa None (üstüne yazılmaz)."""
    if not r["ders_gerekli"]:
        return None
    from .bilgi import ders_yaz

    ornek = ", ".join(f"{s['kod']} ({s['kapsama']})" for s in r["dusuk"][:3])
    try:
        yol = ders_yaz(
            ayar,
            ISABET_DERS,
            belirti=f"Plan isabeti kapsama medyanı {r['kapsama_medyan']} ({r['madde']} madde); örnek: {ornek}",
            sebep="Madde yazılırken dosya listesi tahmin edildi; ortak modüller (cli, test yardımcısı) atlandı.",
            cozum="Komut ekleniyorsa cli.py'yi ve ortak yardımcıları da listeye yaz; `yh dosyalar --olc` ile izle.",
            yakala="`yh dosyalar --olc` çıktısındaki plan isabeti satırı; kapsama medyanı eşik altı.",
        )
    except YhHata:
        return None
    return yol.name
