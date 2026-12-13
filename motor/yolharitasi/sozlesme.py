"""Sürümlü dış sözleşme (P06): dış ajanların okuduğu JSON uçları `"sozlesme": "v1"` alanını taşır.

Uçlar ve alanları `docs/sozlesme.v1.md`'de; `tests/test_sozlesme_v1.py` her ucu örnek haritada çalıştırıp alanları ve
tipleri denetler. v1 içinde alan eklenebilir; alan silinir, yeniden adlandırılır ya da tipi değişirse sürüm `v2` olur.
"""

from __future__ import annotations

from typing import Any

SURUM = "v1"


def isaretle(veri: dict[str, Any]) -> dict[str, Any]:
    """`sozlesme` alanı başta olacak biçimde kopya döner."""
    return {"sozlesme": SURUM, **{k: v for k, v in veri.items() if k != "sozlesme"}}
