"""Geriye uyumluluk yönlendiricisi (shim): tek kaynak `01-VAREZ-BEYIN/varez_beyin`.

`yh_ajan` ve `yh_ajan.<alt>` içe aktarmaları doğrudan `sys.modules` üzerinden
`varez_beyin` modül nesnelerine takma ad (alias) olarak bağlanır; böylece iki taraf
aynı kota defterini, yönlendiriciyi ve test yamalarını (`mock.patch`) paylaşır.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

_ALT_MODULLER = (
    "tipler",
    "guvenlik",
    "kota",
    "adaptorler",
    "secici",
    "yerel_dongu",
    "yonlendirici",
    "angarya",
    "hafiza_kilit",
    "sureklilik",
    "kopru",
)


def _beyin_kok_bul() -> Path:
    env_yol = os.environ.get("VAREZ_BEYIN_KOK", "").strip()
    adaylar: list[Path] = []
    if env_yol:
        adaylar.append(Path(env_yol))
    # .../00-YOL-HARITASI/ROADMAP/motor/yh_ajan/__init__.py -> .../01-VAREZ-BEYIN
    bura = Path(__file__).resolve()
    if len(bura.parents) > 4:
        adaylar.append(bura.parents[4] / "01-VAREZ-BEYIN")
    adaylar.append(Path("C:/VAREZ-SIRKET/01-VAREZ-BEYIN"))
    for aday in adaylar:
        if (aday / "varez_beyin" / "__init__.py").is_file():
            return aday
    raise ImportError("varez_beyin paketi bulunamadı (01-VAREZ-BEYIN veya VAREZ_BEYIN_KOK kontrol et)")


_KOK = _beyin_kok_bul()
_KOK_STR = str(_KOK)
if _KOK_STR not in sys.path:
    sys.path.insert(0, _KOK_STR)

_VB = importlib.import_module("varez_beyin")

for _ad in _ALT_MODULLER:
    _mod = importlib.import_module(f"varez_beyin.{_ad}")
    sys.modules[f"{__name__}.{_ad}"] = _mod
    globals()[_ad] = _mod

__all__ = list(getattr(_VB, "__all__", ()))
for _isim in __all__:
    if hasattr(_VB, _isim):
        globals()[_isim] = getattr(_VB, _isim)
