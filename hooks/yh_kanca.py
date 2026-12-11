"""Eklenti kancası başlatıcısı: `python3 hooks/yh_kanca.py baslangic|bitis|yazma|kapanis|okuma` (stdin: kanca JSON)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))

try:
    if sys.argv[1:] == ["okuma"]:  # EKO-IDX-6: okuma günlüğü (PostToolUse); kendisi sessizdir
        from yolharitasi.eko.okuma import main

        sys.exit(main([]))
    from yolharitasi.kanca import main
except Exception:  # noqa: BLE001 — kanca oturumu asla bozmaz
    sys.exit(0)

sys.exit(main(sys.argv[1:]))
