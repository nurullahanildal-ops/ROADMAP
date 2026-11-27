"""Eklenti kancası başlatıcısı: `py -3.12 hooks/yh_kanca.py baslangic|bitis|yazma|kapanis` (stdin: Claude Code kanca JSON'u)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))

try:
    from yolharitasi.kanca import main
except Exception:  # noqa: BLE001 — kanca oturumu asla bozmaz
    sys.exit(0)

sys.exit(main(sys.argv[1:]))
