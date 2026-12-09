"""EKO-KSF-36: öteki projenin olay günlüğünden istenen sayım yalnız o günlüğün durduğu makinede yapılır.

Olay günlüğü (`_durum`) git'te izlenmez ve her projenin kendi harita klasöründedir. Kabul böyle bir sayım istiyor
ve maddede `makine::` kısıtı yoksa iş paketi uyarır.
"""

from __future__ import annotations

import re

from .bicim import Madde
from .sahiplik import _makine_siniri

_GUNLUK = re.compile(r"olaylar\.jsonl|olay günlü[kğ]")
_BASKA_PROJE = re.compile(r"\b(?:öteki|ikinci|başka|diğer) (?:bir )?proje")


def uyari(m: Madde) -> str | None:
    """Başlık / kabul öteki projenin olay günlüğüne bakıyor ve makine kısıtı yoksa uyarı metni; yoksa None."""
    metin = " ".join([m.baslik, *m.alanlar.get("kabul", [])]).replace("İ", "i").casefold()
    if not (_GUNLUK.search(metin) and _BASKA_PROJE.search(metin)) or _makine_siniri(m):
        return None
    return (
        "ölçüm yeri: öteki projenin olay günlüğü git'te değil, yalnız denemenin koştuğu makinede durur; "
        "günlük burada yoksa sayı uydurma, maddeye `makine::` kısıtı iste (deneme sürüyorsa sayımı hemen rapora yaz)"
    )
