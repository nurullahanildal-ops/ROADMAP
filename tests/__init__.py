import sys
from pathlib import Path

_MOTOR = str(Path(__file__).resolve().parent.parent / "motor")
if _MOTOR not in sys.path:
    sys.path.insert(0, _MOTOR)

# Yer imi (yerimi.py) testlerde kullanıcının gerçek ~/.yolharitasi dizinine dokunmaz.
import os  # noqa: E402
import tempfile  # noqa: E402

os.environ["YH_EV"] = tempfile.mkdtemp(prefix="yh-ev-")

os.environ.setdefault("YH_TARAYICI", "0")  # testler gerçek tarayıcı açmaz (MOT-HRT-4a)
