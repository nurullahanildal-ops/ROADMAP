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


def kutu_sorulari(veri: Any) -> list[dict[str, Any]]:
    """`yh kutu --json` çıktısının soru listesi. v1 biçimi `{"sozlesme": "v1", "sorular": [...]}`; v1 öncesinin düz listesi de
    kabul edilir (geçiş dönemi okuyucusu). Başka biçim ya da bilinmeyen sürüm `ValueError`."""
    if isinstance(veri, list):
        sorular: Any = veri
    elif isinstance(veri, dict) and veri.get("sozlesme", SURUM) == SURUM:
        sorular = veri.get("sorular")
    else:
        raise ValueError(f"yh kutu --json çıktısı tanınmadı: {type(veri).__name__}"
                         + (f", sözleşme {veri.get('sozlesme')!r}" if isinstance(veri, dict) else ""))
    if not isinstance(sorular, list) or not all(isinstance(s, dict) for s in sorular):
        raise ValueError("yh kutu --json: sorular listesi değil")
    return sorular
