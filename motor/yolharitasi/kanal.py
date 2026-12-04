"""Kanal bağlayıcısı (MOT-KOS-98a): yeni kutu sorusunu `[kanal] motor = "komut"` komutuna stdin JSON olarak verir.

Komut kutu kaydını (kimlik, proje, soru, oneri, secenekler …) tek JSON olarak stdin'den alır. Komut yoksa hiçbir şey olmaz;
komut çökerse, sıfırdan farklı çıkarsa ya da zaman aşarsa hata olay günlüğüne `kanal_hata` yazılır, soru kutuda durur.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

from . import kutu, olay
from .ayar import Ayar, kanal_komut
from .hata import YhHata

ZAMAN_ASIMI = 30


def gonder(ayar: Ayar, kayit: dict[str, Any]) -> bool:
    """Kaydı kanal komutuna yollar. Gönderildiyse True; komut yok ya da hata varsa False (hata olaya yazılır)."""
    try:
        komut = kanal_komut(ayar.ham)
    except YhHata as e:
        olay.yaz(ayar.durum_dizini, "kanal_hata", kutu=kayit.get("kimlik"), hata=str(e)[:120])
        return False
    if not komut:
        return False
    try:
        r = subprocess.run(
            komut,
            input=json.dumps(kayit, ensure_ascii=False),
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=ZAMAN_ASIMI,
        )
    except (OSError, subprocess.SubprocessError) as e:
        olay.yaz(ayar.durum_dizini, "kanal_hata", kutu=kayit.get("kimlik"), hata=f"{type(e).__name__}: {e}"[:120])
        return False
    if r.returncode != 0:
        iz = (r.stderr or r.stdout or "").strip().splitlines()
        olay.yaz(
            ayar.durum_dizini,
            "kanal_hata",
            kutu=kayit.get("kimlik"),
            hata=f"çıkış {r.returncode}: {iz[-1] if iz else ''}"[:120],
        )
        return False
    return True


def ekle_ve_gonder(
    ayar: Ayar, soru: str, secenekler: list[str], oneri: str, madde: str = "", ajan: str = ""
) -> dict[str, Any]:
    """Soruyu kutuya yazar; kayıt YENİYSE kanala yollar (aynı bekleyen soru ikinci kez gönderilmez)."""
    once = {k.get("kimlik") for k in kutu.oku()}
    kayit = kutu.ekle(ayar.kok.name, ayar.kok, soru, secenekler, oneri, madde=madde, ajan=ajan)
    if kayit.get("kimlik") not in once:
        gonder(ayar, kayit)
    return kayit
