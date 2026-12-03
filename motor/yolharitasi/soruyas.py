"""Kişiye sorulan soruların yaşı ve cevap süresi (MOT-VRM-20a, F-0048). Yan etkisiz; olay günlüğünden hesaplar.

Soru anı: `soru` olayı ya da `kos_kaydet` (sonuc=soru). Cevap anı: `cevap` olayı. Bir madde birden çok kez sorulabilir;
her cevap kendinden önceki son açık soruyla eşlenir. Bekleyen sorunun yaşı: son cevaptan sonraki ilk sorudan beri.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import median
from typing import Any


@dataclass
class SoruSure:
    acik: dict[str, datetime] = field(default_factory=dict)  # madde id -> cevapsız sorunun soruluş anı
    cevap: list[timedelta] = field(default_factory=list)  # cevaplanan her soru için bekleme süresi

    def yas(self, mid: str, simdi: datetime) -> timedelta | None:
        z = self.acik.get(mid)
        return simdi - z if z else None

    def ortanca(self) -> timedelta | None:
        return timedelta(seconds=median(s.total_seconds() for s in self.cevap)) if self.cevap else None


def _zaman(k: dict[str, Any]) -> datetime | None:
    try:
        z = datetime.fromisoformat(str(k.get("zaman")))
    except ValueError:
        return None
    return z if z.tzinfo else z.astimezone()


def _soru_mu(k: dict[str, Any]) -> bool:
    return k.get("olay") == "soru" or (k.get("olay") == "kos_kaydet" and k.get("sonuc") == "soru")


def hesapla(olaylar: list[dict[str, Any]]) -> SoruSure:
    s = SoruSure()
    for k in olaylar:
        mid = str(k.get("id") or "")
        if not mid:
            continue
        if _soru_mu(k):
            z = _zaman(k)
            if z:
                s.acik.setdefault(mid, z)  # yeniden sorma yaşı sıfırlamaz
        elif k.get("olay") == "cevap":
            z, bas = _zaman(k), s.acik.pop(mid, None)
            if z and bas and z >= bas:
                s.cevap.append(z - bas)
    return s


def sure_metni(t: timedelta) -> str:
    sn = max(0, int(t.total_seconds()))
    if sn >= 86400:
        return f"{sn // 86400} gün"
    if sn >= 3600:
        return f"{sn // 3600} saat"
    return f"{max(1, sn // 60)} dk"
