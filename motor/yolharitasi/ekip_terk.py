"""Ekip kipi: öteki makinenin bıraktığı iş bu makineyi boşuna bekletmez (kişi isteği 2026-12-07).

Sahiplik 24 saatte bayatlar; öteki makinenin koşusu durmuşsa bu kadar beklemek gereksizdir. Seçimden önce sahiplikler
nabızla (`refs/yh/nabiz/<makine>`) karşılaştırılır, kişiye `--zorla` sorulmaz:

- `alan`: sahiplik `ALAN_SN`'den eski, makinede koşu yok. Yalnız aynı alan / ortak dosya engeli kalkar; madde, zinciri
  ve ona bağlı işler öteki makinede kalır (kişi orada elle yürütüyor olabilir).
- `madde`: üstüne `MADDE_SN` boyunca sahiplikte ve dalında iz yok, ya da sahiplik bayat. Madde devralınabilir.

İtilmiş ama ana dala birleşmemiş dalı olan iş bitmiş sayılır, hiç açılmaz (yoksa yeniden yapılırdı). Nabzı hiç olmayan
makine için yalnız 24 saat kuralı geçer.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import Any

from . import ekip
from .ayar import Ayar
from .hata import YhHata

ALAN_SN = 30 * 60
MADDE_SN = 2 * 3600
SESSIZ_SN = 3600  # "koşu var" diyen nabız bu kadar eskiyse makine kapanmış sayılır


def _yas(zaman: object, simdi: float) -> float:
    try:
        return simdi - datetime.fromisoformat(str(zaman)).timestamp()
    except ValueError:
        return float("inf")


def _kosu_yok(nabiz: dict[str, Any] | None, simdi: float) -> bool:
    if not nabiz or "kosu" not in nabiz:
        return False
    return not nabiz["kosu"] or _yas(nabiz.get("zaman"), simdi) > SESSIZ_SN


def _derece(ayar: Ayar, s: ekip.Sahiplik, nabiz: dict[str, Any] | None, simdi: float) -> str:
    from .ekip_kos import ana_dal

    bayat = ekip.bayat(s, simdi)
    if not bayat and not _kosu_yok(nabiz, simdi):
        return ""
    ana, ref = f"refs/remotes/{ekip.uzak_adi(ayar.kok)}/{ana_dal(ayar)}", f"refs/remotes/{ekip.uzak_adi(ayar.kok)}/{s.dal}"
    iz = ekip._git(ayar.kok, "log", "-1", "--format=%cI", ref, "--")[1] if s.dal else ""
    if iz and ref != ana and ekip._git(ayar.kok, "merge-base", "--is-ancestor", ref, ana)[0] != 0:
        return ""
    son_iz = min(_yas(s.zaman, simdi), _yas(iz, simdi))
    return "madde" if bayat or son_iz > MADDE_SN else "alan"


def isaretle(ayar: Ayar, liste: list[ekip.Sahiplik], saat: Callable[[], float] = time.time) -> list[ekip.Sahiplik]:
    """Başka makinelerin bırakılmış sahipliklerine `terk` yazar. Nabız okunamazsa liste olduğu gibi döner."""
    from . import ekip_uzak

    simdi, biz = saat(), ekip.makine_adi(ayar.kok)
    if not any(s.makine != biz and _yas(s.zaman, simdi) > ALAN_SN for s in liste):
        return liste
    try:
        nabizlar = ekip_uzak._oku(ayar.kok, ekip_uzak.NABIZ, ekip_uzak._refler(ayar.kok, ekip_uzak.NABIZ))
    except YhHata:
        return liste
    return [
        replace(s, terk=_derece(ayar, s, nabizlar.get(s.makine), simdi))
        if s.makine != biz and _yas(s.zaman, simdi) > ALAN_SN else s
        for s in liste
    ]
