"""Teşhis ölçüm çekirdeği (MOT-SRG-13a, F-0055): olay günlüğünden ters giden konuya kanıt çıkarır.

Salt okuma, saf işlev: girdi `olay.oku()` listesi, çıktı sözlük. Ölçüler: gün başına ekleme / bitirme, iş başına süre ve
jeton (ilk yarı ↔ son yarı eğilimi), boşa deneme, dosya isabeti, durma nedenleri, alan dağılımı, tekrar eden bayraklar.
Neden metinleri sayılmadan önce kalıba indirilir (madde kodu, yol, sayı atılır) ki aynı neden tek satırda toplansın.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any

BITIS_OLAYLARI = ("bitti", "otomatik_bitti")
ESIK_EGILIM = 0.2  # son yarı ortalaması ilk yarıdan %20'den çok saparsa eğilim var
_KOD = re.compile(r"\b[A-Za-z]{2,5}-[A-Za-z]{2,5}-\d+[a-z]*\b")
_YOL = re.compile(r"[\w.\-]*[/\\][\w./\\\-]*")
_SAYI = re.compile(r"\d+")
_BOSLUK = re.compile(r"\s+")
_BAYRAK = re.compile(r"bayrak:\s*(bulgu|uyum)\s+(.+)$", re.IGNORECASE)


def _zaman(o: dict[str, Any]) -> datetime | None:
    try:
        return datetime.fromisoformat(str(o.get("zaman")))
    except ValueError:
        return None


def kalip(metin: Any, uzunluk: int = 80) -> str:
    """Neden metnini sayılabilir kalıba indirir: madde kodu, yol, sayı atılır; küçük harf; kısaltılır."""
    s = _KOD.sub("<kod>", str(metin or ""))
    s = _YOL.sub("<yol>", s)
    s = _SAYI.sub("#", s)
    return _BOSLUK.sub(" ", s).strip().lower()[:uzunluk]


def alan(kimlik: Any) -> str:
    """Madde kimliğinden alan kodu: `mot-kos-67a` → `MOT-KOS`."""
    parca = str(kimlik or "").split("-")
    return "-".join(parca[:2]).upper() if len(parca) >= 3 else "?"


def suz(olaylar: list[dict[str, Any]], gun: int | None = None, simdi: datetime | None = None) -> list[dict[str, Any]]:
    """Son `gun` günün olayları (zamansız olay atılır). `gun=None`: hepsi."""
    if gun is None:
        return list(olaylar)
    sonuc = []
    for o in olaylar:
        z = _zaman(o)
        if z is None:
            continue
        an = simdi or datetime.now(z.tzinfo)
        if z >= an - timedelta(days=gun):
            sonuc.append(o)
    return sonuc


def gunluk(olaylar: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Gün başına eklenen ve biten madde sayısı; `net` = ekle − bitti."""
    g: dict[str, dict[str, int]] = defaultdict(lambda: {"ekle": 0, "bitti": 0, "net": 0})
    for o in olaylar:
        z = _zaman(o)
        if z is None:
            continue
        gun = z.date().isoformat()
        if o.get("olay") == "ekle":
            g[gun]["ekle"] += 1
        elif o.get("olay") in BITIS_OLAYLARI:
            g[gun]["bitti"] += 1
    for d in g.values():
        d["net"] = d["ekle"] - d["bitti"]
    return dict(sorted(g.items()))


def _ortalama(sayilar: list[float]) -> float:
    return sum(sayilar) / len(sayilar) if sayilar else 0.0


def egilim(sayilar: list[float]) -> dict[str, Any]:
    """İlk yarı ↔ son yarı ortalaması; `yon`: artıyor | azalıyor | sabit | az veri (4'ten az ölçüm)."""
    if len(sayilar) < 4:
        return {"ilk": _ortalama(sayilar), "son": _ortalama(sayilar), "yon": "az veri"}
    yari = len(sayilar) // 2
    ilk, son = _ortalama(sayilar[:yari]), _ortalama(sayilar[yari:])
    oran = (son - ilk) / ilk if ilk else 0.0
    yon = "artıyor" if oran > ESIK_EGILIM else "azalıyor" if oran < -ESIK_EGILIM else "sabit"
    return {"ilk": round(ilk, 1), "son": round(son, 1), "yon": yon}


def _kos_kayitlari(olaylar: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [o for o in olaylar if o.get("olay") in ("kos_kaydet", "kos_deneme")]


def is_basina(olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Başarılı koşu (`kos_kaydet`) başına süre (sn), jeton, araç çağrısı: ortalama, en büyük, eğilim."""
    kayit = [o for o in olaylar if o.get("olay") == "kos_kaydet" and o.get("sonuc") == "tamam"]
    sonuc: dict[str, Any] = {"sayi": len(kayit)}
    for alan_adi in ("sure", "token", "arac"):
        dizi = [float(o[alan_adi]) for o in kayit if isinstance(o.get(alan_adi), int | float)]
        enb = max(kayit, key=lambda o: o.get(alan_adi) or 0, default=None)
        sonuc[alan_adi] = {
            "ortalama": round(_ortalama(dizi), 1),
            "en_buyuk": (enb.get("id"), enb.get(alan_adi)) if enb and dizi else None,
            "egilim": egilim(dizi),
        }
    return sonuc


def bosa_deneme(olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Kapanmayan koşu denemesi ve reddedilen `bitti`: sayı, harcanan jeton/süre, en çok tekrar eden maddeler."""
    bosa = [o for o in _kos_kayitlari(olaylar) if o.get("sonuc") != "tamam"]
    ret = [o for o in olaylar if o.get("olay") == "bitti_reddi"]
    toplam = len(_kos_kayitlari(olaylar))
    madde = Counter(str(o.get("id")) for o in bosa + ret)
    return {
        "deneme": len(bosa),
        "toplam_kosu": toplam,
        "oran": round(len(bosa) / toplam, 2) if toplam else 0.0,
        "token": sum(int(o.get("token") or 0) for o in bosa),
        "sure": sum(int(o.get("sure") or 0) for o in bosa),
        "ret": len(ret),
        "tekrar_eden": [(k, n) for k, n in madde.most_common() if n >= 2],
    }


def dosya_isabeti(olaylar: list[dict[str, Any]]) -> dict[str, Any]:
    """Önerilen dosya ↔ gerçekten okunan: ortak / okunan oranı ve en sık eksik kalan dosyalar."""
    onerilen = okunan = ortak = olculen = 0
    eksik: Counter[str] = Counter()
    for o in _kos_kayitlari(olaylar):
        i = o.get("isabet")
        if not isinstance(i, dict):
            continue
        olculen += 1
        onerilen += int(i.get("onerilen") or 0)
        okunan += int(i.get("okunan") or 0)
        ortak += int(i.get("ortak") or 0)
        eksik.update(str(y) for y in i.get("eksik_ornek") or [])
    return {
        "olculen": olculen,
        "onerilen": onerilen,
        "okunan": okunan,
        "ortak": ortak,
        "isabet": round(ortak / okunan, 2) if okunan else 0.0,
        "kapsama": round(ortak / onerilen, 2) if onerilen else 0.0,
        "sik_eksik": eksik.most_common(5),
    }


def durma_nedenleri(olaylar: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """Sürücü durması, kapanmayan deneme ve `bitti` reddi nedenleri, kalıba indirilip sayılmış (çoktan aza)."""
    c: Counter[str] = Counter()
    for o in olaylar:
        tur = o.get("olay")
        if tur == "kos_sur_bitti":
            c["sürücü: " + kalip(o.get("neden"))] += 1
        elif tur == "bitti_reddi":
            c["ret: " + kalip(str(o.get("neden") or "").split(";")[0])] += 1
        elif tur in ("kos_kaydet", "kos_deneme") and o.get("sonuc") != "tamam":
            c["deneme: " + kalip(o.get("ozet"))] += 1
    return c.most_common()


def alan_dagilimi(olaylar: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Alan başına eklenen, biten, boşa giden deneme sayısı."""
    d: dict[str, dict[str, int]] = defaultdict(lambda: {"ekle": 0, "bitti": 0, "bosa": 0})
    for o in olaylar:
        tur = o.get("olay")
        if tur == "ekle":
            d[alan(o.get("id"))]["ekle"] += 1
        elif tur in BITIS_OLAYLARI:
            d[alan(o.get("id"))]["bitti"] += 1
        elif tur in ("kos_kaydet", "kos_deneme") and o.get("sonuc") != "tamam":
            d[alan(o.get("id"))]["bosa"] += 1
    return dict(sorted(d.items(), key=lambda kv: -(kv[1]["ekle"] + kv[1]["bitti"])))


def _bayraklar(o: dict[str, Any]) -> list[str]:
    sonuc = []
    ham = o.get("bayrak")  # günlük biçimi: bayrak = bulgu|uyum, bayrak_not = not
    if isinstance(ham, str) and ham.strip():
        sonuc.append(f"{ham.strip().lower()} {o.get('bayrak_not') or ''}".strip())
    for parca in str(o.get("ozet") or "").split("·"):
        m = _BAYRAK.search(parca.strip())
        if m:
            sonuc.append(f"{m.group(1).lower()} {m.group(2)}")
    return sonuc


def tekrar_bayraklar(olaylar: list[dict[str, Any]], en_az: int = 2) -> list[dict[str, Any]]:
    """Koşu özetlerindeki `bayrak: bulgu|uyum …` notları; aynı kalıp `en_az` kez geçerse tekrar sayılır."""
    madde: dict[str, list[str]] = defaultdict(list)
    for o in _kos_kayitlari(olaylar):
        for b in _bayraklar(o):
            madde[kalip(b)].append(str(o.get("id")))
    sonuc = [{"kalip": k, "sayi": len(v), "maddeler": v} for k, v in madde.items() if len(v) >= en_az]
    return sorted(sonuc, key=lambda b: -int(b["sayi"]))


def olc(olaylar: list[dict[str, Any]], gun: int | None = None, simdi: datetime | None = None) -> dict[str, Any]:
    """Bütün ölçüler tek sözlükte."""
    s = suz(olaylar, gun, simdi)
    gl = gunluk(s)
    return {
        "gun": gun,
        "olay": len(s),
        "gunluk": gl,
        "toplam": {"ekle": sum(d["ekle"] for d in gl.values()), "bitti": sum(d["bitti"] for d in gl.values())},
        "is": is_basina(s),
        "bosa": bosa_deneme(s),
        "isabet": dosya_isabeti(s),
        "durma": durma_nedenleri(s),
        "alan": alan_dagilimi(s),
        "bayrak": tekrar_bayraklar(s),
    }


def metin(r: dict[str, Any], en_cok: int = 5) -> str:
    """Ölçüm özetini düz Türkçe satırlara çevirir."""
    t = r["toplam"]
    satir = [f"Ölçüm ({r['gun']} gün)" if r.get("gun") else "Ölçüm (tüm günlük)"]
    satir.append(f"- eklenen {t['ekle']}, biten {t['bitti']}, net {t['ekle'] - t['bitti']:+d}")
    for g, d in list(r["gunluk"].items())[-en_cok:]:
        satir.append(f"  {g}: +{d['ekle']} / -{d['bitti']}")
    i = r["is"]
    if i["sayi"]:
        for ad, birim in (("sure", "sn"), ("token", "jeton"), ("arac", "araç")):
            e = i[ad]["egilim"]
            satir.append(f"- iş başına {birim}: ort. {i[ad]['ortalama']:g} · eğilim {e['yon']} ({e['ilk']:g} → {e['son']:g})")
    b = r["bosa"]
    satir.append(f"- boşa deneme {b['deneme']}/{b['toplam_kosu']} (jeton {b['token']}), ret {b['ret']}")
    if b["tekrar_eden"]:
        satir.append("  tekrar eden: " + ", ".join(f"{k} ×{n}" for k, n in b["tekrar_eden"][:en_cok]))
    s = r["isabet"]
    satir.append(f"- dosya isabeti {s['isabet']:.0%} ({s['ortak']}/{s['okunan']} okunan), kapsama {s['kapsama']:.0%}")
    if r["durma"]:
        satir.append("- durma nedenleri:")
        satir += [f"  {n} × {k}" for k, n in r["durma"][:en_cok]]
    if r["alan"]:
        satir.append("- alan: " + ", ".join(f"{a} +{d['ekle']}/-{d['bitti']}" for a, d in list(r["alan"].items())[:en_cok]))
    for f in r["bayrak"][:en_cok]:
        satir.append(f"- tekrar eden bayrak ×{f['sayi']}: {f['kalip']}")
    return "\n".join(satir)
