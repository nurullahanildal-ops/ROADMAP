"""MOT-BAS-108: Windows'ta pid canlılığı os.kill ile sorulmaz (os.kill orada süreci öldürür)."""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))

from yolharitasi import kos, olay  # noqa: E402

MOTOR = Path(__file__).resolve().parent.parent / "motor" / "yolharitasi"


class PidCanli(unittest.TestCase):
    def test_kendi_pid_canli(self):
        self.assertTrue(olay.pid_canli(os.getpid()))
        self.assertTrue(kos.yasiyor(os.getpid()))

    def test_gecersiz_pid(self):
        for f in (olay.pid_canli, kos.yasiyor):
            self.assertFalse(f(0))
            self.assertFalse(f(-5))

    def test_biten_surec_olu(self):
        p = subprocess.Popen([sys.executable, "-c", "pass"])
        p.wait()
        self.assertFalse(olay.pid_canli(p.pid))
        self.assertFalse(kos.yasiyor(p.pid))

    @unittest.skipUnless(os.name == "nt", "yalnız Windows")
    def test_windowsta_os_kill_cagrilmaz(self):
        with mock.patch("os.kill", side_effect=AssertionError("os.kill çağrıldı")):
            self.assertTrue(olay.pid_canli(os.getpid()))
            self.assertTrue(kos.yasiyor(os.getpid()))

    def test_kaynakta_os_kill_nt_dalindan_sonra(self):
        """Her `os.kill(` çağrısından önce, aynı işlevde `os.name == "nt"` dalı bulunmalı."""
        for yol in MOTOR.glob("*.py"):
            kaynak = yol.read_text(encoding="utf-8")
            for m in re.finditer(r"(?<!`)\bos\.kill\(", kaynak):
                bas = kaynak.rfind("\ndef ", 0, m.start())
                govde = kaynak[bas:m.start()]
                self.assertIn('os.name == "nt"', govde, f"{yol.name}: nt dalı olmadan os.kill")


if __name__ == "__main__":
    unittest.main()
