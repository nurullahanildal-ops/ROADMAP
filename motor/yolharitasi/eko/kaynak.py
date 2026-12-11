"""EKO-VRZ-2a: kaynak adaptörü; VAREZ arbiter'ını salt okur (`snapshot`, `need_for`, `fits`).

İsteğe bağlıdır (K-0403): ayarda `[[motor]]` kaydı ya da arbiter dosyası yoksa `var=False` döner, hata olmaz.
Kök yalnız o kayıttan gelir. Ad ve modül `[eko] kaynak_motor` / `kaynak_modul` ile değiştirilebilir.

Arbiter ayrı süreçte yüklenir (`-I -B`): öteki deponun modülleri yh sürecine karışmaz, o depoya `.pyc` yazılmaz.
Yuva almaz, model boşaltmaz; yalnız ölçüm ve karar okunur.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..ayar import Ayar, motorlar

MOTOR_ADI = "VAREZ"
MODUL = "varez.resources.arbiter"
ZAMAN_ASIMI = 30.0

_BETIK = """
import importlib, json, sys
kok, modul, tur = sys.argv[1:4]
sys.path.insert(0, kok)
a = importlib.import_module(modul)
durum = a.snapshot()
sonuc = {"durum": durum}
if tur:
    ihtiyac = a.need_for(tur)
    sonuc["ihtiyac"] = {"vram": ihtiyac.vram, "commit": ihtiyac.commit}
    sonuc["sigar"] = bool(a.fits(ihtiyac, durum))
print(json.dumps(sonuc))
"""


@dataclass(frozen=True)
class Kaynak:
    """Arbiter okuması. `durum`: boş VRAM / commit (MB; ölçülemeyen None). `sigar`: tür sorulmadıysa None."""

    var: bool
    neden: str = ""
    durum: dict[str, Any] = field(default_factory=dict)
    ihtiyac: dict[str, int] | None = None
    sigar: bool | None = None


def _kok(ayar: Ayar, ad: str) -> Path | None:
    aranan = ad.casefold()
    for m in motorlar(ayar):
        if aranan in {x.casefold() for x in (m.ad, *m.takma)}:
            return m.kok
    return None


def oku(ayar: Ayar, tur: str = "", zaman_asimi: float = ZAMAN_ASIMI) -> Kaynak:
    """Arbiter'ın anlık ölçümü; `tur` verilirse o iş türünün ihtiyacı ve sığıp sığmadığı. Okunamazsa `var=False` + neden."""
    eko = ayar.ham.get("eko", {})
    eko = eko if isinstance(eko, dict) else {}
    ad = str(eko.get("kaynak_motor") or MOTOR_ADI)
    modul = str(eko.get("kaynak_modul") or MODUL)
    kok = _kok(ayar, ad)
    if kok is None:
        return Kaynak(False, f"ayarda [[motor]] {ad} yok")
    if not kok.joinpath(*modul.split(".")).with_suffix(".py").is_file():
        return Kaynak(False, f"{ad} kökünde arbiter dosyası yok")
    try:
        c = subprocess.run(
            [sys.executable, "-I", "-B", "-c", _BETIK, str(kok.resolve()), modul, tur],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=zaman_asimi,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return Kaynak(False, f"arbiter çalışmadı: {type(e).__name__}")
    if c.returncode != 0:
        son = (c.stderr.strip().splitlines() or [f"çıkış {c.returncode}"])[-1]
        return Kaynak(False, f"arbiter okunamadı: {son[:200]}")
    try:
        veri = json.loads(c.stdout.strip().splitlines()[-1])
        return Kaynak(True, "", dict(veri["durum"]), veri.get("ihtiyac"), veri.get("sigar"))
    except (ValueError, LookupError, TypeError):
        return Kaynak(False, "arbiter çıktısı anlaşılmadı")
