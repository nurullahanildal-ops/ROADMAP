"""EKO-KSF-14: cp1252 konsolda (GitHub Windows koşucusu) giriş betikleri Türkçe çıktıda çökmez."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def _kos(*arg: str) -> subprocess.CompletedProcess[bytes]:
    ortam = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    return subprocess.run([sys.executable, *arg], cwd=KOK, env=ortam, capture_output=True, timeout=60)


class Cp1252Giris(unittest.TestCase):
    def test_turkce_cikti_cokmez(self) -> None:
        for arg, kod in (
            (("kur.py", "--help"), 0),
            (("kur_kullanici.py", "--help"), 0),
            (("yh.py", "--help"), 0),
            (("motor/yolharitasi/birlesim_surucu.py",), 2),
            (("-m", "tests.paralel", "--help"), 0),  # CI test çalıştırıcısı: yardım metni Türkçe ("süreç")
        ):
            with self.subTest(betik=" ".join(arg)):
                r = _kos(*arg)
                hata = r.stderr.decode("utf-8", errors="replace")
                self.assertNotIn("UnicodeEncodeError", hata)
                self.assertEqual(r.returncode, kod, hata)
                (r.stdout + r.stderr).decode("utf-8")  # çıktı UTF-8

    def test_print_eden_her_giris_utf8_ayarlar(self) -> None:
        """Yeni giriş betiği eklenince UTF-8 ayarı unutulmasın."""
        yollar = [*KOK.glob("*.py"), *(KOK / "hooks").glob("*.py"), *(KOK / "motor").rglob("*.py")]
        yollar += [p for p in (KOK / "tests").rglob("*.py") if not p.name.startswith("test_")]
        eksik = []
        for p in yollar:
            m = p.read_text(encoding="utf-8")
            if 'if __name__ == "__main__":' in m and "print(" in m and "reconfigure" not in m:
                eksik.append(p.relative_to(KOK).as_posix())
        self.assertEqual(eksik, [])


if __name__ == "__main__":
    unittest.main()
