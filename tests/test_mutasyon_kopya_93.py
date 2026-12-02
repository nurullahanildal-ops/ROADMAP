"""MOT-BAS-93: testler hangi motoru yüklüyorsa kopyanın motoru olmalı (mutasyon kopyası tuzağı)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yolharitasi

KOK = Path(__file__).resolve().parent.parent


class YuklenenMotorTest(unittest.TestCase):
    def test_motor_testlerle_ayni_koktan(self) -> None:
        yol = Path(yolharitasi.__file__).resolve()
        self.assertTrue(yol.is_relative_to(KOK / "motor"), yol)

    def test_yabanci_pythonpath_durdurur(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "yolharitasi").mkdir()
            env = dict(os.environ, PYTHONPATH=d, PYTHONIOENCODING="utf-8")
            r = subprocess.run(
                [sys.executable, "-c", "import tests"],
                cwd=KOK, env=env, capture_output=True, text=True, encoding="utf-8",
            )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("PYTHONPATH başka motor", r.stderr)


if __name__ == "__main__":
    unittest.main()
