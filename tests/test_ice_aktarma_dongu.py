"""Her motor modülü taze süreçte ilk içe aktarılan olarak yüklenir (2026-12-07, S-0097).

EKO-KSF-17 `dogrula.py` başına `sira` ekleyince `sira → evre → dogrula` döngüsü yalnız `kos` önce yüklenmeyen süreçlerde
ImportError verdi; kanca başlatıcısı hatayı yutup sessizce hiçbir şey yazmadı. Aynı süreçteki testler bunu göremez.
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1] / "motor"


def _moduller() -> list[str]:
    paket = MOTOR / "yolharitasi"
    return sorted(
        "yolharitasi." + ".".join(p.relative_to(paket).with_suffix("").parts)
        for p in paket.rglob("*.py")
        if p.name not in ("__init__.py", "__main__.py")
    )


def _yukle(ad: str) -> tuple[str, str]:
    ortam = {**os.environ, "PYTHONPATH": str(MOTOR), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(
        [sys.executable, "-c", f"import {ad}"], capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=ortam, stdin=subprocess.DEVNULL, timeout=120, check=False,
    )
    return ad, "" if r.returncode == 0 else (r.stderr.strip().splitlines() or ["?"])[-1]


class IceAktarmaDonguTesti(unittest.TestCase):
    def test_her_modul_taze_surecte_yuklenir(self) -> None:
        with ThreadPoolExecutor(max_workers=8) as havuz:
            hatalar = [f"{ad}: {h}" for ad, h in havuz.map(_yukle, _moduller()) if h]
        self.assertEqual(hatalar, [])


if __name__ == "__main__":
    unittest.main()
