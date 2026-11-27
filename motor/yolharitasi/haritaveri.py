"""Harita veri dosyası `_durum/harita.json` (F-0012, MOT-HRT-1). VS Code paneli ve tarayıcı sayfası yalnız bunu okur;
mantık burada, sayfa yalnız çizer.

Pano (MOT-HRT-1a): kaldığımız yer, son devir kartı, commit'lenmemiş iş, sıradaki 5 iş, kişiden beklenen kapı ve sorular,
ilerleme ve bitiş tahmini. `yh uret` (her durum değişikliğinde `ag` tüketicisi) yeniler. Hesap hiçbir şey yazmaz (imleç
almaz); okuma kipinde (`ayar.salt_okuma`) dosya da yazılmaz."""

from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
from typing import Any

from . import beyin, cizim, git, olay
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .gorunum import sayilar
from .harita import Harita
from .sira import acar, bekleme_nedeni, imlec, sirala

VERI_BICIMI = 1
DOSYA = "harita.json"
SIRADAKI = 5
DEGISEN_EN_COK = 20  # dosya listesi kısılır; sayı tam kalır


def yol(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def _madde(h: Harita, m: Madde) -> dict[str, Any]:
    return {
        "id": m.id,
        "kod": m.kod,
        "baslik": m.baslik,
        "yol": h.yol_adi(m),
        "durum": h.etkin(m),
        "sade": m.deger("sade") or "",
    }


def _olay_ozet(k: dict[str, Any] | None) -> dict[str, Any] | None:
    if not k:
        return None
    return {"olay": k.get("olay"), "zaman": k.get("zaman"), "id": k.get("id")}


def _kaldik(h: Harita, m: Madde | None, son: dict[str, Any] | None, otomatik: bool) -> dict[str, Any] | None:
    if m is None:
        return None
    kapandi = beyin.kapandi_mi(h, m)
    siradaki = m if not kapandi else imlec(h, otomatik)
    return {
        **_madde(h, m),
        "kapandi": kapandi,
        "kabul": m.deger("kabul") or "",
        "kalan": [c.kod for c in m.cocuklar if h.etkin(c) not in BITMIS][:3],
        "son_olay": _olay_ozet(son),
        "siradaki": siradaki.kod if siradaki else None,
    }


def _son_devir(ayar: Ayar, olaylar: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Son devir kartı: `_durum/devir.md`'nin kod bloğu (çerçeve çizgileri hariç) + son `devir` olayı."""
    kart: list[str] = []
    with contextlib.suppress(OSError):
        satirlar = (ayar.durum_dizini / "devir.md").read_text(encoding="utf-8").splitlines()
        if "```" in satirlar:
            bas = satirlar.index("```") + 1
            son = next((i for i in range(bas, len(satirlar)) if satirlar[i] == "```"), len(satirlar))
            kart = [s for s in satirlar[bas:son] if s.strip() and "───" not in s]  # çerçeve çizgileri hariç
    k = next((x for x in reversed(olaylar) if x.get("olay") == "devir"), None)
    if not kart and k is None:
        return None
    yaz = next((s.split(None, 1)[1] for s in kart if s.startswith("Yaz ") and len(s.split(None, 1)) > 1), "")
    return {
        "zaman": k.get("zaman") if k else None,
        "siradaki": k.get("siradaki") if k else None,
        "sohbet": k.get("sohbet") if k else None,
        "yaz": yaz,
        "kart": kart,
    }


def _commitlenmemis(ayar: Ayar, h: Harita, degisen: list[str], sahibi: dict[str, list[str]]) -> dict[str, Any]:
    return {
        "sayi": len(degisen),
        "dosyalar": degisen[:DEGISEN_EN_COK],
        "sahipsiz": beyin.sahipsiz_degisen(ayar, degisen, sahibi),
        "sahipli": {h.maddeler[i].kod: yollar for i, yollar in sahibi.items()},
        "son_commit": git.son_commit(ayar.kok),
    }


def _kisiden(h: Harita, otomatik: bool) -> dict[str, Any]:
    ters = h.ters_bagimli()
    kapilar = []
    for m in h.maddeler.values():
        if m.yaprak and m.kutu in " /" and (n := bekleme_nedeni(h, m, otomatik)) and n.startswith("kapı"):
            kapilar.append({**_madde(h, m), "neden": n})
    sorular = []
    for m in sorted((x for x in h.maddeler.values() if x.kutu == "?"), key=lambda x: -acar(h, x, ters)):
        sorular.append(
            {
                **_madde(h, m),
                "soru": m.deger("soru") or m.baslik,
                "secenek": list(m.alanlar.get("secenek", [])),
                "oneri": m.deger("oneri") or "",
                "acar": acar(h, m, ters),
            }
        )
    return {"sayi": len(kapilar) + len(sorular), "kapilar": kapilar, "sorular": sorular}


def _bitis(ayar: Ayar, h: Harita) -> dict[str, Any]:
    s = sayilar(h)
    t = cizim.tahmin(ayar, h)
    kms = cizim.kilometreler(ayar, h)
    acik = next(((a, b, n) for a, b, n in kms if n and b < n), None)
    return {
        "toplam": s["toplam"],
        "biten": s["biten"],
        "yuzde": (100 * s["biten"] // s["toplam"]) if s["toplam"] else 0,
        "acik_sorun": s["acik_sorun"],
        "engelli": s["engelli"],
        "tahmin": {
            "metin": f"~{cizim._hafta(t.olasi)}" if t.olasi else "bitti",
            "en_iyi_gun": round(t.en_iyi, 1),
            "olasi_gun": round(t.olasi, 1),
            "kotu_gun": round(t.kotu, 1),
            "gunluk": round(t.gunluk, 2),
            "guven": t.guven,
        },
        "kilometre": {"ad": acik[0], "biten": acik[1], "toplam": acik[2]} if acik else None,
        "kilometreler": [{"ad": a, "biten": b, "toplam": n} for a, b, n in kms],
    }


def pano(ayar: Ayar, h: Harita, otomatik: bool = False) -> dict[str, Any]:
    """Panonun bütün verisi; dosyaya, imlece, olay günlüğüne dokunmaz."""
    olaylar = olay.oku(ayar.durum_dizini)
    degisen = git.commitlenmemis(ayar.kok)
    son_m, son, sahibi = beyin.son_is(h, olaylar, degisen)
    m = imlec(h, otomatik)
    return {
        "kaldigimiz_yer": _kaldik(h, son_m, son, otomatik),
        "simdi": {**_madde(h, m), "yapiliyor": m.kutu == "/"} if m else None,
        "son_devir": _son_devir(ayar, olaylar),
        "commitlenmemis": _commitlenmemis(ayar, h, degisen, sahibi),
        "siradaki": [_madde(h, x) for x in sirala(h, otomatik) if x.kutu != "/"][:SIRADAKI],
        "kisiden": _kisiden(h, otomatik),
        "bitis": _bitis(ayar, h),
    }


def veri(ayar: Ayar, h: Harita, otomatik: bool = False) -> dict[str, Any]:
    return {"bicim": VERI_BICIMI, "proje": ayar.ad, "uretildi": olay.simdi(), "pano": pano(ayar, h, otomatik)}


def yaz(ayar: Ayar, h: Harita, otomatik: bool = False) -> Path | None:
    """`_durum/harita.json`'u yeniler (geçici dosya + yer değiştirme: izleyen panel yarım dosya okumaz).
    Okuma kipinde yazmaz, None döner."""
    if ayar.salt_okuma:
        return None
    hedef = yol(ayar)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_name(hedef.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri(ayar, h, otomatik), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    try:
        os.replace(gecici, hedef)
    finally:
        with contextlib.suppress(OSError):
            gecici.unlink()
    return hedef
