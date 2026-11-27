"""Sinir ağı (MOT-AG-1a): bir komut durumu değiştirince türetilmiş dosyalar kendiliğinden yenilenir.

Tek bağ tablosu: olay (komut adı) → tüketiciler. `yay` her yazma komutundan sonra tablodaki tüketicileri sırayla çalıştırır.
Bir tüketici hata verirse asıl komut bozulmaz; hata uyarı olarak döner, kalan tüketiciler çalışmaya devam eder.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import geribag, gorunum, kapanis, yerimi
from .ayar import Ayar

GORUNUM = "gorunum"
YERIMI = "yerimi"
GERIBAG = "geribag"
KAPANIS = "kapanis"

# Olay → tüketici adları (sıralı). Yeni bağ buraya bir satır.
OLAYLAR: dict[str, tuple[str, ...]] = {
    "alan": (GORUNUM,),
    "ice": (GORUNUM,),
    "yarim": (GORUNUM,),
    "ayarla": (GORUNUM,),
    "basla": (GORUNUM, YERIMI),
    "bitti": (GORUNUM, YERIMI, KAPANIS, GERIBAG),
    "iptal": (GORUNUM, YERIMI, KAPANIS),
    "ekle": (GORUNUM, GERIBAG),
    "sorun": (GORUNUM, GERIBAG),
    "kapat": (GORUNUM, GERIBAG),
    "cevap": (GORUNUM, GERIBAG),
    "bagla": (GORUNUM, GERIBAG),
    "oncelik": (GORUNUM,),
    "yeniden": (GORUNUM, GERIBAG),
    "uygula": (GORUNUM, GERIBAG),
    "fikir": (GORUNUM, GERIBAG),
    "sor": (GORUNUM, GERIBAG),
    "karar": (GERIBAG,),
    "ders": (GERIBAG,),
    "devir": (YERIMI,),
}

DEGISTIREN = frozenset(k for k, t in OLAYLAR.items() if GORUNUM in t)


def _gorunum(ayar: Ayar) -> Any:
    if not ayar.ham.get("gorunum", {}).get("otomatik", True):
        return None
    return gorunum.uret(ayar)  # Roadmap her durum değişikliğinde yenilenir (§11.1)


TUKETICILER: dict[str, Callable[[Ayar], Any]] = {
    GORUNUM: _gorunum,
    YERIMI: yerimi.guncelle,
    GERIBAG: geribag.guncelle,
    KAPANIS: kapanis.guncelle,
}


def tuketiciler(olay: str) -> tuple[str, ...]:
    return OLAYLAR.get(olay, ())


def yay(ayar: Ayar, olay: str, *, salt: bool = False) -> list[str]:
    """Olayın tüketicilerini çalıştırır; hata veren tüketici için uyarı satırı döner. `salt`: yazmayan kip, hiçbiri çalışmaz."""
    if salt:
        return []
    uyarilar: list[str] = []
    for ad in tuketiciler(olay):
        try:
            TUKETICILER[ad](ayar)
        except Exception as e:  # noqa: BLE001 — tüketici hatası asıl komutu bozmaz
            uyarilar.append(f"uyarı: {ad} yenilenemedi ({olay}): {e}")
    return uyarilar
