"""Ders: Açık stdin denemesi communicate ile yapılmaz.

communicate() girdi yoksa stdin'i hemen kapatır; input() EOFError alır, takılma görünmez.
Takılma denemesi: stdin=PIPE açık, çıktı dosyaya, p.wait(timeout)."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BEKLEYEN = "input(); print('bitti')"
TESTLER = Path(__file__).parent


class AcikStdinTest(unittest.TestCase):
    def _calistir(self, **kw: object) -> subprocess.Popen[str]:
        return subprocess.Popen(  # noqa: S603
            [sys.executable, "-I", "-c", BEKLEYEN],
            stdin=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            **kw,  # type: ignore[call-overload]
        )

    def test_communicate_beklemeyi_gizler(self) -> None:
        with tempfile.TemporaryFile("w+") as cikti:
            p = self._calistir(stdout=cikti, stderr=subprocess.DEVNULL)
            p.communicate(timeout=30)
            self.assertNotEqual(p.returncode, 0, "EOFError ile düşmeli: bekleme görünmedi")

    def test_acik_stdin_beklemeyi_gosterir(self) -> None:
        with tempfile.TemporaryFile("w+") as cikti:
            p = self._calistir(stdout=cikti, stderr=subprocess.DEVNULL)
            try:
                with self.assertRaises(subprocess.TimeoutExpired):
                    p.wait(timeout=1)  # takıldı: doğru deneme
            finally:
                p.kill()
                p.wait()

    def test_testlerde_takilma_denemesi_communicate_kullanmaz(self) -> None:
        """Bir test dosyası hem stdin=PIPE hem `.communicate()` (input'suz) kullanıyorsa bekleme denemesi sahtedir."""
        kotu = []
        for f in sorted(TESTLER.glob("test_*.py")):
            if f.name == Path(__file__).name:
                continue
            m = f.read_text(encoding="utf-8")
            if "stdin=subprocess.PIPE" in m and re.search(r"\.communicate\(\s*(timeout=\w+)?\s*\)", m):
                kotu.append(f.name)
        self.assertEqual(kotu, [], f"açık stdin denemesi communicate ile: {kotu}")


if __name__ == "__main__":
    unittest.main()
