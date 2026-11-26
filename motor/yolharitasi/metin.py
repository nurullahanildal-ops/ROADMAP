"""Türkçe metin eşleme: sadeleştirme, kök sözcük, benzerlik (model yok, jeton yok)."""

from __future__ import annotations

import re

_CEVIR = str.maketrans("ıİğĞüÜşŞöÖçÇâÂîÎûÛ", "iigguussooccaaiiuu")
_DUR = frozenset(
    "ve ile bir bu şu o da de mi mı mu mü ne için gibi daha çok en ya veya ama ki olarak olan yalnız her hiç".split()  # noqa: SIM905
)


def sade(metin: str) -> str:
    return metin.translate(_CEVIR).casefold()


def kokler(metin: str, uzunluk: int = 5) -> set[str]:
    """3+ harfli sözcüklerin ilk `uzunluk` harfi (kaba Türkçe kök)."""
    sozcukler = re.findall(r"[a-z0-9]+", sade(metin))
    dur = {sade(d) for d in _DUR}
    return {s[:uzunluk] for s in sozcukler if len(s) >= 3 and s not in dur}


def benzerlik(a: str, b: str) -> float:
    ka, kb = kokler(a), kokler(b)
    if not ka or not kb:
        return 0.0
    return len(ka & kb) / len(ka | kb)


def kapsama(soru: str, metin: str) -> float:
    """Sorunun köklerinin metinde geçen oranı (arama için)."""
    ks = kokler(soru)
    if not ks:
        return 0.0
    return len(ks & kokler(metin)) / len(ks)


def kisa_ad(metin: str, sinir: int = 50) -> str:
    return re.sub(r'[\\/:*?"<>|#^\[\]]', "", metin).strip()[:sinir].strip()
