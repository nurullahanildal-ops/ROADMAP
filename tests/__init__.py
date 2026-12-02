import sys
from pathlib import Path

_MOTOR = str(Path(__file__).resolve().parent.parent / "motor")
if _MOTOR not in sys.path:
    sys.path.insert(0, _MOTOR)

# Mutasyon kopyası tuzağı: PYTHONPATH başka bir motor/'a gösteriyorsa testler yine depodaki motoru yükler
# ve her mutasyon "kaçar". Sessiz geçmek yerine dur; kopyaya motor + tests birlikte alınıp kökünde koşulur.
import os as _os  # noqa: E402

for _p in filter(None, _os.environ.get("PYTHONPATH", "").split(_os.pathsep)):
    _pp = Path(_p).resolve()
    if (_pp / "yolharitasi").is_dir() and _pp != Path(_MOTOR).resolve():
        raise RuntimeError(
            f"PYTHONPATH başka motor gösteriyor ({_pp}); testler {_MOTOR} yükler. "
            "Kopyaya motor + tests birlikte alın, testleri kopyanın kökünde koşun."
        )

# Yer imi (yerimi.py) testlerde kullanıcının gerçek ~/.yolharitasi dizinine dokunmaz.
import os  # noqa: E402
import tempfile  # noqa: E402

os.environ["YH_EV"] = tempfile.mkdtemp(prefix="yh-ev-")

os.environ["YH_TARAYICI"] = "0"  # testler gerçek tarayıcı açmaz (MOT-HRT-4a); dışarıdan "1" gelse de ezilir

# Ortam değişkeni tek başına yetmez (bir test "1" yapıp sahte açıcı koymayı unutabilir): modüldeki gerçek açıcı da
# etkisizleştirilir. Açmayı sınayan testler `mock.patch.object(harita_sayfa, "ACICI", ...)` ile
# kendi açıcısını verir (MOT-BAS-100).
from yolharitasi import harita_sayfa as _hs  # noqa: E402

_hs.ACICI = lambda _adres: False
