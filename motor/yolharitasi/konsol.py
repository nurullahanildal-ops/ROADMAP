"""Konsolsuz süreçte alt süreç pencere açmasın (Windows).

`pythonw` (ör. `yh-ekip-dinle` görevi, dakikada bir) ya da DETACHED_PROCESS ile başlayan motorun konsolu yoktur;
böyle bir süreçte her konsol çocuğu (`git`, `gh`, `py` …) kendi penceresini açar: dakikada bir ardı ardına cmd
pencereleri. `kur()` bu durumda `subprocess.Popen`'e `CREATE_NO_WINDOW` ekler: çocuk gizli konsolla açılır, onun
çocukları da o gizli konsolu paylaşır. Konsolu olan süreçte (terminal, gizli konsol) hiçbir şey değişmez; bilerek
yeni konsol / ayrık süreç isteyen çağrıya (`CREATE_NEW_CONSOLE`, `DETACHED_PROCESS`) dokunulmaz.
"""

from __future__ import annotations

import functools
import os
import subprocess
from typing import Any

CREATE_NO_WINDOW = 0x08000000
_BILEREK = 0x00000010 | 0x00000008  # CREATE_NEW_CONSOLE | DETACHED_PROCESS
_ISARET = "_yh_konsolsuz"


def konsol_var() -> bool:
    """Bu sürecin bir konsolu (görünür ya da gizli) var mı? Windows dışı hep True."""
    if os.name != "nt":
        return True
    try:
        import ctypes

        # kod sayfası 0 = konsol yok (gizli konsolda pencere tutamacı da 0 olduğundan GetConsoleWindow yanıltır)
        return bool(getattr(ctypes, "windll").kernel32.GetConsoleCP())  # noqa: B009
    except (AttributeError, OSError):
        return True


def bayrak_ekle(bayrak: int) -> int:
    return bayrak if bayrak & _BILEREK else bayrak | CREATE_NO_WINDOW


def kur(konsol: bool | None = None) -> bool:
    """Konsol yoksa `Popen`'i bir kez sarar. Sardıysa (ya da önceden sarılmışsa) True."""
    if os.name != "nt":
        return False
    if getattr(subprocess.Popen.__init__, _ISARET, False):
        return True
    if konsol_var() if konsol is None else konsol:
        return False
    asil = subprocess.Popen.__init__

    @functools.wraps(asil)
    def __init__(self: subprocess.Popen[Any], *argv: Any, **kw: Any) -> None:
        if len(argv) < 14:  # creationflags 14. konumsal parametre; konumsal verilmişse dokunma
            kw["creationflags"] = bayrak_ekle(kw.get("creationflags") or 0)
        asil(self, *argv, **kw)

    setattr(__init__, _ISARET, True)
    subprocess.Popen.__init__ = __init__  # type: ignore[method-assign]
    return True


def kaldir() -> None:
    """Testler için: sarmayı geri al."""
    sarili = subprocess.Popen.__init__
    if getattr(sarili, _ISARET, False):
        subprocess.Popen.__init__ = sarili.__wrapped__  # type: ignore[attr-defined,method-assign]
