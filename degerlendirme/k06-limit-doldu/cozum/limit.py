"""Kullanım limiti."""

from typing import Any


def doldu(satirlar: dict[str, Any], simdi: float, esik: float = 99) -> tuple[str, float] | None:
    """`satirlar`: {"five_hour": {"used_percentage": 97.0, "resets_at": 1700000000}, ...}"""
    dolu: list[tuple[str, float]] = []
    for ad, s in satirlar.items():
        if not isinstance(s, dict):
            continue
        yuzde, sifir = s.get("used_percentage"), s.get("resets_at")
        if yuzde is None or sifir is None:
            continue
        if float(yuzde) >= esik and float(sifir) > simdi:
            dolu.append((ad, sifir))
    return max(dolu, key=lambda x: float(x[1])) if dolu else None
