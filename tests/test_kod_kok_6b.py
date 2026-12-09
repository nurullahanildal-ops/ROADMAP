"""EKO-CKR-6b: kod tarayan modüller kod kökünü kullanır; harita kökü kod sanılmaz."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import backend, dosya_tahmin
from yolharitasi.ayar import yukle


def _git(dizin: Path, *a: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=dizin, check=True, capture_output=True)


class KodKokTesti(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        ana = Path(t.name).resolve()
        self.harita = ana / "harita"
        self.kod = ana / "kod"
        self.harita.mkdir()
        self.kod.mkdir()
        (self.harita / ".yolharitasi.toml").write_text(
            '[proje]\nad = "t"\nkod = "T"\nkod_dizini = "../kod"\n', encoding="utf-8"
        )
        (self.kod / "uygulama.py").write_text("x = 1\n", encoding="utf-8")
        (self.kod / "package.json").write_text('{"dependencies": {"vite": "1"}}', encoding="utf-8")
        (self.harita / "not.md").write_text("harita\n", encoding="utf-8")
        _git(self.kod, "init", "-q")
        _git(self.kod, "add", "-A")
        _git(self.kod, "commit", "-q", "-m", "ilk")
        self.ayar = yukle(self.harita)

    def test_izlenen_kod_deposundan(self) -> None:
        self.assertEqual(sorted(dosya_tahmin.izlenen(self.ayar)), ["package.json", "uygulama.py"])

    def test_backend_izlenen_kod_deposundan(self) -> None:
        self.assertEqual(sorted(backend._izlenen(self.ayar) or []), ["package.json", "uygulama.py"])

    def test_kod_kok_haritadan_ayri(self) -> None:
        self.assertEqual(self.ayar.kod_kok, self.kod)
        self.assertEqual(self.ayar.kok, self.harita)
        self.assertNotIn("not.md", backend._izlenen(self.ayar) or [])


if __name__ == "__main__":
    unittest.main()
