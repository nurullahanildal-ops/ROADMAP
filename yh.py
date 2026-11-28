"""`yh` başlatıcısı: `python3 <depo>/yh.py <komut>` (Windows `py -3`) = `python -m yolharitasi <komut>` (PYTHONPATH gerekmez)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "motor"))

from yolharitasi.cli import main  # noqa: E402

sys.exit(main())
