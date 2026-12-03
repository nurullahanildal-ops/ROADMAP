"""Teşhis ölçüm çekirdeği (MOT-SRG-13a, F-0055): olay günlüğünden ters giden konuya kanıt çıkarır.

Salt okuma, saf işlev: girdi `olay.oku()` listesi, çıktı sözlük. Ölçüler: gün başına ekleme / bitirme, iş başına süre ve
jeton (ilk yarı ↔ son yarı eğilimi), boşa deneme, dosya isabeti, durma nedenleri, alan dağılımı, tekrar eden bayraklar.
Neden metinleri sayılmadan önce kalıba indirilir (madde kodu, yol, sayı atılır) ki aynı neden tek satırda toplansın.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import olay

BITIS_OLAYLARI = ("bitti", "otomatik_bitti")
ESIK_EGILIM = 0.2  # son yarı ortalaması ilk yarıdan %20'den çok saparsa eğilim var
_KOD = re.compile(r"\b[A-Za-z]{2,5}-[A-Za-z]{2,5}-\d+[a-z]*\b")
_YOL = re.compile(r"[\w.\-]*[/\\][\w./\\\-]*")
_SAYI = re.compile(r"\d+")
_BOSLUK = re.compile(r"\s+")
_BAYRAK = re.compile(r"bayrak:\s*(bulgu|uyum)\s+(.+)$", re.IGNORECASE)


SATIR = "_satir"  # canlı günlükteki satır numarası (1'den); arşiv olayında yok
SATIR_ORNEK = 3  # kanıt başına en çok bu kadar satır numarası (en yeniler)


def oku(durum_dizini: Path) -> list[dict[str, Any]]:
    """`olay.oku()` gibi; canlı `olaylar.jsonl` olayları dosyadaki satır numarasını (`_satir`) taşır (MOT-SRG-20):
    teşhis kanıtı `olaylar.jsonl:<satır>` biçiminde sorgu kaydına girebilsin."""
    sonuc: list[dict[str, Any]] = []
    for p in olay.parcalar(durum_dizini):
        sonuc.extend(olay._satirlar(p))
    yol = durum_dizini / olay.GUNLUK
    if yol.is_file():
        for n, s in enumerate(yol.read_text(encoding="utf-8").splitlines(), start=1):
            if not s.strip():
                continue
            try:
                o = json.loads(s)
            except json.JSONDecodeError:
                continue
            if isinstance(o, dict):
                o[SATIR] = n
                sonuc.append(o)
    return sonuc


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


# ölçü → kanıt olay türleri ve konu sözcükleri (MOT-SRG-13b). Konu sözcüğü kökle eşlenir: "yavaşladı" ⊃ "yavaş".
OLCULER: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "toplam": (("ekle", *BITIS_OLAYLARI), ("plan", "şaş", "birik", "büyü", "ekle", "bitm", "bitir", "ilerle", "kuyruk")),
    "is": (("kos_kaydet",), ("yavaş", "süre", "uzun", "jeton", "token", "pahal", "maliyet", "araç", "hız")),
    "bosa": (
        ("kos_kaydet", "kos_deneme", "bitti_reddi"),
        ("boşa", "deneme", "ret", "red", "kapanm", "tekrar", "hata", "test", "düş", "kırık", "jeton"),
    ),
    "isabet": (("kos_kaydet", "kos_deneme"), ("dosya", "okuma", "oku", "isabet", "bağlam", "kapsam", "tahmin")),
    "durma": (
        ("kos_sur_bitti", "bitti_reddi", "kos_deneme", "kos_kaydet"),
        ("dur", "takıl", "neden", "sürücü", "ret", "hata", "kapanm", "tekrar", "test", "kırık"),
    ),
    "alan": (("ekle", *BITIS_OLAYLARI, "kos_kaydet", "kos_deneme"), ("alan", "dağılım", "hangi", "nere")),
    "bayrak": (("kos_kaydet", "kos_deneme"), ("bayrak", "bulgu", "uyum", "tekrar", "belge", "eski")),
}


# koşu kaydını yalnız başarılıysa (`tamam`) ya da yalnız başarısızsa (`degil`) sayan ölçüler
_KOS_SONUC = {"is": "tamam", "bosa": "degil", "durma": "degil"}


def kanit(olaylar: list[dict[str, Any]], turler: tuple[str, ...], sonuc: str = "", ornek: int = 2) -> dict[str, Any]:
    """Ölçünün dayandığı olaylar: tür başına sayı, zaman aralığı, örnek madde kimlikleri.
    `sonuc`: koşu kaydı süzgeci (`tamam` | `degil` | boş: hepsi)."""

    def uyar(o: dict[str, Any]) -> bool:
        if o.get("olay") not in turler:
            return False
        if sonuc and o.get("olay") in ("kos_kaydet", "kos_deneme"):
            return (o.get("sonuc") == "tamam") == (sonuc == "tamam")
        return True

    secilen = [o for o in olaylar if uyar(o)]
    zaman = sorted(z.isoformat(timespec="minutes") for o in secilen if (z := _zaman(o)) is not None)
    kim: list[str] = []
    for o in reversed(secilen):  # en yeni örnek önce
        k = o.get("id")
        if k and str(k) not in kim:
            kim.append(str(k))
        if len(kim) >= ornek:
            break
    satir = sorted(o[SATIR] for o in secilen if isinstance(o.get(SATIR), int))[-SATIR_ORNEK:]
    return {
        "sayi": dict(Counter(str(o.get("olay")) for o in secilen)),
        "ilk": zaman[0] if zaman else "",
        "son": zaman[-1] if zaman else "",
        "ornek": kim,
        "satir": satir,
    }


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
        "kanit": {ad: kanit(s, turler, _KOS_SONUC.get(ad, "")) for ad, (turler, _) in OLCULER.items()},
    }


SINIR = 4096  # metin özeti en çok bu kadar bayt (UTF-8)


def _kanit_satiri(k: dict[str, Any] | None) -> str:
    if not k or not k["sayi"]:
        return "  kanıt: günlükte olay yok"
    sayi = ", ".join(f"{t} {n}" for t, n in sorted(k["sayi"].items(), key=lambda kv: -kv[1]))
    aralik = f" · {k['ilk']} → {k['son']}" if k["ilk"] else ""
    ornek = f" · örnek {', '.join(k['ornek'])}" if k["ornek"] else ""
    satir = f" · satır {', '.join(str(n) for n in k.get('satir', []))}" if k.get("satir") else ""
    return f"  kanıt: olaylar.jsonl {sayi}{aralik}{ornek}{satir}"


def _bloklar(r: dict[str, Any], en_cok: int) -> dict[str, list[str]]:
    b: dict[str, list[str]] = {}
    t = r["toplam"]
    satir = [f"- eklenen {t['ekle']}, biten {t['bitti']}, net {t['ekle'] - t['bitti']:+d}"]
    satir += [f"  {g}: +{d['ekle']} / -{d['bitti']}" for g, d in list(r["gunluk"].items())[-en_cok:]]
    b["toplam"] = satir
    i = r["is"]
    if i["sayi"]:
        satir = []
        for ad, birim in (("sure", "sn"), ("token", "jeton"), ("arac", "araç")):
            e = i[ad]["egilim"]
            enb = f" · en büyük {i[ad]['en_buyuk'][0]} {i[ad]['en_buyuk'][1]}" if i[ad]["en_buyuk"] else ""
            satir.append(
                f"- iş başına {birim}: ort. {i[ad]['ortalama']:g} · eğilim {e['yon']} ({e['ilk']:g} → {e['son']:g}){enb}"
            )
        b["is"] = satir
    d = r["bosa"]
    satir = [f"- boşa deneme {d['deneme']}/{d['toplam_kosu']} (jeton {d['token']}, {d['sure']} sn), ret {d['ret']}"]
    if d["tekrar_eden"]:
        satir.append("  tekrar eden: " + ", ".join(f"{k} ×{n}" for k, n in d["tekrar_eden"][:en_cok]))
    b["bosa"] = satir
    s = r["isabet"]
    satir = [f"- dosya isabeti {s['isabet']:.0%} ({s['ortak']}/{s['okunan']} okunan), kapsama {s['kapsama']:.0%}"]
    if s["sik_eksik"]:
        satir.append("  sık eksik: " + ", ".join(f"{y} ×{n}" for y, n in s["sik_eksik"][:en_cok]))
    b["isabet"] = satir
    if r["durma"]:
        b["durma"] = ["- durma nedenleri:"] + [f"  {n} × {k}" for k, n in r["durma"][:en_cok]]
    if r["alan"]:
        a = list(r["alan"].items())[:en_cok]
        b["alan"] = ["- alan: " + ", ".join(f"{ad} +{v['ekle']}/-{v['bitti']} boşa {v['bosa']}" for ad, v in a)]
    if r["bayrak"]:
        b["bayrak"] = [
            f"- tekrar eden bayrak ×{f['sayi']}: {f['kalip']} ({', '.join(f['maddeler'][:3])})" for f in r["bayrak"][:en_cok]
        ]
    return b


def _koklar(konu: str) -> list[str]:
    return [w for w in re.findall(r"\w+", konu.lower()) if len(w) >= 3]


def puan(ad: str, satirlar: list[str], konu: str) -> int:
    """Ölçünün konuyla ilgisi: konu sözcüğü ölçünün anahtar köküyle (2 puan) ya da satır metniyle (1 puan) eşleşir."""
    koklar = _koklar(konu)
    if not koklar:
        return 0
    anahtar = OLCULER.get(ad, ((), ()))[1]
    govde = " ".join(satirlar).lower()
    p = 0
    for w in koklar:
        if any(w.startswith(k) or k.startswith(w) for k in anahtar):
            p += 2
        if w in govde:
            p += 1
    return p


def metin(r: dict[str, Any], en_cok: int = 5, konu: str = "", sinir: int = SINIR) -> str:
    """Ölçüm özetini düz Türkçe satırlara çevirir: her ölçünün altında kanıt satırı, konuyla ilgili ölçü önde,
    toplam en çok `sinir` bayt (sığmayan ölçü sondan atılır, atıldığı yazılır)."""
    bas = f"Ölçüm ({r['gun']} gün, {r['olay']} olay)" if r.get("gun") else f"Ölçüm (tüm günlük, {r['olay']} olay)"
    if konu.strip():
        bas += f" · konu: {konu.strip()[:80]}"
    bloklar = _bloklar(r, en_cok)
    sira = list(bloklar)
    sira.sort(key=lambda ad: -puan(ad, bloklar[ad], konu))  # kararlı: eşit puanda özgün sıra
    parca = [bloklar[ad] + [_kanit_satiri(r.get("kanit", {}).get(ad))] for ad in sira]
    satir = [bas]
    for n, blok in enumerate(parca):
        kalan = len(parca) - n - 1
        aday = "\n".join(satir + blok)
        not_ = f"… {kalan} ölçü 4 KB sınırına sığmadı" if kalan else ""
        if len((aday + ("\n" + not_ if not_ else "")).encode("utf-8")) > sinir:
            satir.append(f"… {len(parca) - n} ölçü 4 KB sınırına sığmadı")
            break
        satir += blok
    sonuc = "\n".join(satir)
    while len(sonuc.encode("utf-8")) > sinir:  # tek blok bile sığmazsa satır satır kırp
        sonuc = sonuc.rsplit("\n", 1)[0] if "\n" in sonuc else sonuc.encode("utf-8")[:sinir].decode("utf-8", "ignore")
    return sonuc
