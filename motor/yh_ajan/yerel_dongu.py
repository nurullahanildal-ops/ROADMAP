"""Geriye uyumluluk shim'i: tek kaynak `varez_beyin.yerel_dongu`."""

from __future__ import annotations

import importlib
import sys

from . import _VB as _VB  # noqa: F401

_HEDEF = importlib.import_module("varez_beyin.yerel_dongu")
sys.modules[__name__] = _HEDEF
