"""Sade satır: maddeye kalıcı `sade::` alanı (MOT-GOR-5a). Kod bilmeyen biri de maddenin ne işe yaradığını okusun.

Kural: tek satır, en çok 90 karakter, madde kodu / dosya yolu / fonksiyon adı yok. Denetim bildirir, sessizce düzeltmez.
"""

from __future__ import annotations

import re

from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .hata import YhHata

SINIR = 90
_KOD_RE = re.compile(r"(?<![\w-])[A-Za-zÇĞİÖŞÜçğıöşü0-9]+(?:-[A-Za-zÇĞİÖŞÜçğıöşü0-9]+)*-\d+[a-z]*(?![\w-])")
_YOL_RE = re.compile(r"(?:[\w.-]+[/\\])+[\w.-]*|\b[\w-]+\.(?:py|md|json|jsonl|toml|js|ts|txt|yml|yaml)\b")
_FONK_RE = re.compile(r"\b\w+\(\)|`[^`]*`")


def ihlal(metin: str) -> str:
    """Kurala uymayan sade satırın nedeni; uyuyorsa boş."""
    if not metin.strip():
        return "boş"
    if "\n" in metin or "\r" in metin:
        return "tek satır olmalı"
    if len(metin) > SINIR:
        return f"{len(metin)} karakter > {SINIR}"
    if _KOD_RE.search(metin):
        return "madde kodu var"
    if _YOL_RE.search(metin):
        return "dosya yolu var"
    if _FONK_RE.search(metin):
        return "fonksiyon adı / kod var"
    return ""


def temizle(metin: str) -> str:
    return " ".join(metin.split())


def denetle_yaz(metin: str) -> str:
    """Yazmadan önce: temizler, kurala uymuyorsa YhHata."""
    t = temizle(metin)
    if neden := ihlal(t):
        raise YhHata(f"sade satır kurala uymuyor ({neden}): tek satır, en çok {SINIR} karakter, kod / yol / fonksiyon adı yok")
    return t


def eksik(h: Harita) -> list[Madde]:
    """`sade::` olmayan, iptal edilmemiş, taşınmamış yaprak maddeler (haritadaki sırayla)."""
    sonuc = []
    for m in h.maddeler.values():
        if not m.yaprak or m.kutu == "-" or m.deger("sade") or m.deger("tasindi"):
            continue
        sonuc.append(m)
    return sonuc


def yaz(ayar: Ayar, kimlik: str, metin: str) -> str:
    from . import islem, olay

    t = denetle_yaz(metin)
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        islem._alan(ayar, m.id, "sade", t)
    return t
