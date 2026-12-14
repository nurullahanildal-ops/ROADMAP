"""Kullanım limiti."""

from typing import Any


def doldu(satirlar: dict[str, Any], simdi: float, esik: float = 99) -> tuple[str, float] | None:
    """`satirlar`: {"five_hour": {"used_percentage": 97.0, "resets_at": 1700000000}, ...}"""
    for ad, s in satirlar.items():
        if s["used_percentage"] > esik:
            return ad, s["resets_at"]
    return None
