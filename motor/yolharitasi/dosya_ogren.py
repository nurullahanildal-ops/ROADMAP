"""Paket dosya ipucunu geçmiş isabetten öğren (MOT-KOS-91, K-0234).

Ölçüm: 133 denemede önerilen dosya medyanı 0, ortak=0 oranı %69; dar `dosyalar::` listesi yazma sınırı ihlali ve yeniden
denemeye yol açtı. Bu modül olay günlüğündeki gerçek davranıştan ipucu çıkarır:

- `kos_kaydet` / `kos_deneme` olaylarının `isabet.eksik_ornek`i: okundu ama önerilmedi;
- `yazma_genisledi` (paralel) ve `kos_genislet` (seri, MOT-KOS-91) olaylarının `dosyalar`ı: liste dışı yazıldı.

Maddenin kendi önceki denemeleri ağır (×3), kardeşleri (aynı üst madde, yoksa aynı alan) hafif (×1) sayılır. Yalnız depoda
var olan, harita kasası / `.claude/` dışı, maddenin `dosyalar::` listesinde olmayan yollar döner. Notlara yazmaz.
"""

from __future__ import annotations

from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import Madde
from .dosya_tahmin import _yol_uygun, kardesler
from .harita import Harita
from .sira import dosyalar as _kesin

EN_COK = 6
KENDI = 3.0
KARDES = 1.0
OLAYLAR = ("kos_kaydet", "kos_deneme")
GENISLEME = ("yazma_genisledi", "kos_genislet")


def _yollar(k: dict[str, Any]) -> list[str]:
    ad = k.get("olay")
    if ad in OLAYLAR:
        i = k.get("isabet")
        d = i.get("eksik_ornek") if isinstance(i, dict) else None
    elif ad in GENISLEME:
        d = k.get("dosyalar")
    else:
        return []
    return [str(y).replace("\\", "/") for y in d if str(y).strip()] if isinstance(d, list) else []


def ogren(ayar: Ayar, h: Harita, m: Madde, olaylar: list[dict[str, Any]] | None = None) -> list[str]:
    """Maddeye önerilecek ek dosyalar (puan sırasıyla, en çok `EN_COK`); geçmiş yoksa boş."""
    agirlik = {m.id: KENDI}
    for x in kardesler(h, m):
        agirlik.setdefault(x.id, KARDES)
    kesin = {d.rstrip("/") for d in _kesin(m)}
    puan: dict[str, float] = {}
    for k in olay.oku(ayar.durum_dizini) if olaylar is None else olaylar:
        a = agirlik.get(str(k.get("id")))
        if a is None:
            continue
        for y in set(_yollar(k)):
            puan[y] = puan.get(y, 0.0) + a
    sonuc = []
    for y, _ in sorted(puan.items(), key=lambda kv: (-kv[1], kv[0])):
        if not _yol_uygun(y) or any(y == d or y.startswith(d + "/") for d in kesin):
            continue
        if not (ayar.kod_kok / y).is_file():
            continue
        sonuc.append(y)
        if len(sonuc) >= EN_COK:
            break
    return sonuc
