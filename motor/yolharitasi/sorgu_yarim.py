"""Sorgula yarım proje modu (MOT-SRG-1d, F-0009): 2d ağacından sonra MOT-BAS-10'un 3 sorusu.

Sorular: mimari (amaç ↔ mimari işaretleri, 10a), backend (10b), dosya yapısı ↔ çekirdek (10c).
Çıktı `_durum/sorgu.json` bulgularına `mercek: yarim` ile yazılır (motor ve ajan bulguları kalır,
önceki yarım bulguları yenilenir). Yalnız okur: haritaya yazmaz.
Ağaç (yarim_agac olayı) yoksa denetim çalışmaz: önce `yh yarim agac --uygula`.
"""

from __future__ import annotations

import re
from typing import Any

from . import backend, mimari, olay, sorgu_paket, yapi, yarim
from .ayar import Ayar

SORULAR = {
    "mimari": "amaç ↔ mimari (MOT-BAS-10a)",
    "backend": "backend denetimi (MOT-BAS-10b)",
    "yapi": "dosya yapısı ↔ çekirdek (MOT-BAS-10c)",
}
_YOL = re.compile(r"[\w./\-]+\.[A-Za-z]{1,5}\b")


def agac_var(ayar: Ayar) -> bool:
    return any(o.get("olay") == "yarim_agac" for o in olay.oku(ayar.durum_dizini))


def _kanit(ayar: Ayar, aday: list[str], yedek: str) -> str:
    """İlk geçerli `dosya:satır`; dosya satırsız ise :1; yoksa yedek dosya :1."""
    for a in aday:
        a = a.strip()
        if _gecerli(ayar, a):
            return a
        yol = a.split(":")[0].rstrip("/")
        if yol and _gecerli(ayar, f"{yol}:1"):
            return f"{yol}:1"
    return f"{yedek}:1" if yedek and _gecerli(ayar, f"{yedek}:1") else ""


def _gecerli(ayar: Ayar, kanit: str) -> bool:
    """Kanıt haritada ya da (ayrı ise) kod kökünde olabilir (EKO-CKR-18)."""
    return sorgu_paket.kanit_gecerli(ayar, kanit) or sorgu_paket.kanit_gecerli(yarim._kod_ayari(ayar), kanit)


def _yedek(ayar: Ayar) -> str:
    for ad in ("README.md", "CLAUDE.md"):
        if (ayar.kod_kok / ad).is_file():
            return ad
    kod = yarim.kod_dosyalari(ayar)
    return kod[0] if kod else ""


def _isaret_onemi(s: str) -> str:
    if s.startswith(("döngü", "tanrı modül")):
        return "YÜKSEK"
    if s.startswith(("amaç yok", "yığılma", "katman yok")):
        return "ORTA"
    return "DÜŞÜK"


def _mimari(ayar: Ayar, yedek: str) -> list[dict[str, Any]]:
    from . import onaytur

    o = mimari.ozet(ayar)
    sonuc = []
    # MOT-BAS-61: amaç sorusu onay turunda zaten (bekliyor ya da cevaplı): aynı soru sorgu bulgusu olarak ikinci kez gelmez
    amac_soruldu = any(k.get("konu") == "amac" for k in onaytur._kayitlar(ayar).values())
    for s in mimari.isaretler(o, "."):
        if amac_soruldu and s.startswith("amaç "):
            continue
        dongu = [k for (x, y), k in o.dongu_kaniti.items() if s.startswith(f"döngü: {x} ↔ {y} ")]
        aday = dongu or _YOL.findall(s) + [g for g, _, _ in o.merkez[:1]]
        sonuc.append({"gecis": "mimari", "onem": _isaret_onemi(s), "ozet": s, "kanit": _kanit(ayar, aday, yedek)})
    return sonuc


def _backend(ayar: Ayar, yedek: str) -> list[dict[str, Any]]:
    d = backend.denetle(ayar)
    if not d.backend:
        return []
    return [
        {
            "gecis": "backend",
            "onem": "YÜKSEK" if b.tur == "sorun" else "ORTA",
            "ozet": f"{b.baslik}: {b.oneri}"[:200],
            "kanit": _kanit(ayar, b.kanit, yedek),
        }
        for b in d.bulgular
    ]


def _yapi(ayar: Ayar, yedek: str) -> list[dict[str, Any]]:
    d = yapi.denetle(ayar)
    return [
        {
            "gecis": "yapi",
            "onem": "ORTA" if b.buyuk else "DÜŞÜK",
            "ozet": f"{b.baslik}: {b.oneri}"[:200],
            "kanit": _kanit(ayar, b.kanit, yedek),
        }
        for b in d.bulgular
    ]


def tara(ayar: Ayar) -> dict[str, Any]:
    """Üç soruyu çalıştır. Kanıtı bulunamayan bulgu atılır (kanıtsız bulgu düşer, 1c)."""
    yedek = _yedek(ayar)
    sayim: dict[str, int] = {}
    tum: list[dict[str, Any]] = []
    for ad, f in (("mimari", _mimari), ("backend", _backend), ("yapi", _yapi)):
        bul = [b for b in f(ayar, yedek) if b["kanit"]]
        sayim[ad] = len(bul)
        tum += bul
    sira = {x: i for i, x in enumerate(sorgu_paket.ONEMLER)}
    tum.sort(key=lambda b: (sira[b["onem"]], b["gecis"], b["kanit"], b["ozet"]))
    for b in tum:
        b["mercek"] = "yarim"
    return {"bulgular": tum, "sayim": sayim}


def calistir(ayar: Ayar) -> str:
    from . import sorgu

    if not agac_var(ayar):
        return "sorgula yarim: önce var olanı ağaca dök (yh yarim agac --uygula, MOT-BAS-2d); ağaçsız sorgu çalışmaz"
    from .sorgu_uygula import durumu_tasi

    s = tara(ayar)
    veri = sorgu.oku(ayar)
    durumu_tasi(veri.get("bulgular", []), s["bulgular"])  # MOT-SRG-5: cevaplı bulgu yeniden sorulmaz
    veri["bulgular"] = [b for b in veri.get("bulgular", []) if b.get("mercek") != "yarim"] + s["bulgular"]
    veri["yarim"] = {"zaman": olay.simdi(), "sayim": s["sayim"]}
    sorgu.yaz(ayar, veri)
    olay.yaz(ayar.durum_dizini, "sorgu", eylem="yarim", toplam=len(s["bulgular"]), sayim=s["sayim"])
    satir = [f"sorgula yarim: {len(s['bulgular'])} bulgu"]
    satir += [f"  {ad}: {s['sayim'][k]}" for k, ad in SORULAR.items()]
    satir += [f"- {b['onem']} [{b['gecis']}] {b['ozet']} ({b['kanit']})" for b in s["bulgular"][:10]]
    if len(s["bulgular"]) > 10:
        satir.append(f"  … {len(s['bulgular']) - 10} bulgu daha: yh sorgula durum, _durum/sorgu.json")
    return "\n".join(satir)
