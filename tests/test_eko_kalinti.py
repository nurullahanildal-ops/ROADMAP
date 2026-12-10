"""EKO-DSK-8a: Claude kalıntı taraması."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.eko import kalinti


def _yaz(yol: Path, metin: str = "x") -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8", newline="\n")


def _git(kok: Path, *a: str) -> None:
    subprocess.run(["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, check=True)


class KalintiTaramasi(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.k = Path(self._t.name).resolve() / "proje"
        self.k.mkdir()

    def _adlar(self, t: kalinti.Tarama) -> dict[str, kalinti.Kalinti]:
        return {Path(x.yol).name: x for x in t.kalintilar}

    def test_turler_ve_boyut(self) -> None:
        _yaz(self.k / "Screenshot 1.png", "abcd")
        _yaz(self.k / "run.log", "ab")
        _yaz(self.k / "a.tmp")
        _yaz(self.k / "foto.jpg")
        _yaz(self.k / "src" / "logo.png")  # alt klasörde sıradan görsel: kalıntı değil
        _yaz(self.k / "src" / "kod.py")
        a = self._adlar(kalinti.tara([self.k]))
        self.assertEqual(a["Screenshot 1.png"].tur, "ekran")
        self.assertEqual(a["Screenshot 1.png"].boyut, 4)
        self.assertEqual(a["run.log"].tur, "log")
        self.assertEqual(a["a.tmp"].tur, "gecici")
        self.assertEqual(a["foto.jpg"].tur, "gorsel")
        self.assertNotIn("logo.png", a)
        self.assertNotIn("kod.py", a)

    def test_uretici_playwright(self) -> None:
        _yaz(self.k / ".playwright-mcp" / "page-0001.png")
        k = kalinti.tara([self.k]).kalintilar[0]
        self.assertEqual((k.tur, k.uretici), ("ekran", "playwright"))

    def test_git_izleneni_atlar(self) -> None:
        _git(self.k, "init")
        _yaz(self.k / "izli.log")
        _yaz(self.k / "izsiz.log")
        _git(self.k, "add", "izli.log")
        _git(self.k, "commit", "-m", "x")
        a = self._adlar(kalinti.tara([self.k]))
        self.assertNotIn("izli.log", a)
        self.assertIn("izsiz.log", a)

    def test_bagimlilik_dikkat(self) -> None:
        _yaz(self.k / "run.log")
        _yaz(self.k / "diger.log")
        _yaz(self.k / "README.md", "satır\nrun.log dosyasına bak\n")
        a = self._adlar(kalinti.tara([self.k]))
        self.assertEqual(a["run.log"].karar, "dikkat")
        self.assertEqual(a["run.log"].bagimli[0].satir, 2)
        self.assertEqual(a["diger.log"].karar, "toplanir")

    def test_ek_kok_ve_toplam_salt_okur(self) -> None:
        ek = self.k.parent / ".claude"
        _yaz(ek / "ara.tmp", "123")
        _yaz(self.k / "b.log", "45")
        t = kalinti.tara([self.k], [ek])
        self.assertEqual(t.toplam, 5)
        self.assertEqual({x.proje for x in t.kalintilar}, {"proje", ".claude"})
        self.assertTrue((ek / "ara.tmp").exists())

    def test_olmayan_kok_atlanir(self) -> None:
        t = kalinti.tara([self.k / "yok"])
        self.assertEqual((t.kalintilar, t.toplam), ((), 0))

    def test_node_modules_taranmaz(self) -> None:
        _yaz(self.k / "node_modules" / "p" / "x.log")
        self.assertEqual(kalinti.tara([self.k]).kalintilar, ())


if __name__ == "__main__":
    unittest.main()
