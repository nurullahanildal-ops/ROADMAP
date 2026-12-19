"""Geriye uyumluluk shim'i: tek kaynak `varez_beyin.secici`."""

from __future__ import annotations

import importlib
import sys

from . import _VB as _VB  # noqa: F401

_HEDEF = importlib.import_module("varez_beyin.secici")
sys.modules[__name__] = _HEDEF
