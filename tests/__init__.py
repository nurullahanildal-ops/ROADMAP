import sys
from pathlib import Path

_MOTOR = str(Path(__file__).resolve().parent.parent / "motor")
if _MOTOR not in sys.path:
    sys.path.insert(0, _MOTOR)
