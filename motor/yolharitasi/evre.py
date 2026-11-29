"""Evre kapısını kişinin elle açıp kapatması (MOT-CEK-14c, F-0028): `yh evre ac|kapat [EVRE]`.

Açma `evre_acildi`, kapatma `evre_kapandi` olayı yazar; `sira.son_kapisi` en son olaya bakar.
"""

from __future__ import annotations

from typing import Any

from . import olay
from .ayar import Ayar
from .dogrula import EVRELER
from .hata import YhHata

ACILAN = "evre_acildi"
KAPANAN = "evre_kapandi"


def acik_mi(olaylar: list[dict[str, Any]], evre: str) -> bool:
    """Evre kişice açık mı: bu evre için en son açma / kapatma olayı açmaysa."""
    durum = False
    for k in olaylar:
        if k.get("evre") == evre and k.get("olay") in (ACILAN, KAPANAN):
            durum = k["olay"] == ACILAN
    return durum


def _evre(evre: str) -> str:
    ad = (evre or "son").strip()
    if ad not in EVRELER:
        raise YhHata(f"geçersiz evre: {ad} (geçerli: {', '.join(EVRELER)})")
    if ad != "son":
        raise YhHata(f"{ad} evresi kapıya bağlı değil: yalnız `son` açılır ya da kapatılır")
    return ad


def degistir(ayar: Ayar, eylem: str, evre: str = "son") -> str:
    ad = _evre(evre)
    simdi = acik_mi(olay.oku(ayar.durum_dizini), ad)
    if eylem == "ac":
        if simdi:
            return f"{ad} evre zaten açık"
        olay.yaz(ayar.durum_dizini, ACILAN, evre=ad, kaynak="kisi")
        return f"{ad} evre açıldı: bekleyen {ad} evre işleri sıraya girer"
    if eylem == "kapat":
        if not simdi:
            return f"{ad} evre zaten kapalı"
        olay.yaz(ayar.durum_dizini, KAPANAN, evre=ad, kaynak="kisi")
        return f"{ad} evre kapatıldı: {ad} evre işleri yeniden proje bitmeden bekler"
    raise YhHata(f"bilinmeyen eylem: {eylem} (ac | kapat)")
