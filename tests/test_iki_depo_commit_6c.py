"""EKO-CKR-6c: harita kod deposundan ayrıysa kod ve harita ayrı depolara commit olur."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import git, kos
from yolharitasi.ayar import yukle


def _g(dizin: Path, *a: str) -> str:
    r = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
        cwd=dizin,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return r.stdout


class _M:
    id = "T-1"
    kod = "T-1"
    baslik = "iş"

    def deger(self, _ad: str) -> None:
        return None


class IkiDepoTesti(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        ana = Path(t.name).resolve()
        self.harita, self.kod = ana / "harita", ana / "kod"
        self.harita.mkdir()
        self.kod.mkdir()
        (self.harita / ".yolharitasi.toml").write_text(
            '[proje]\nad = "t"\nkod = "T"\nkod_dizini = "../kod"\n[commit]\noto = true\n', encoding="utf-8"
        )
        (self.harita / "yol-haritasi").mkdir()
        (self.harita / "yol-haritasi" / "Roadmap.md").write_text("a\n", encoding="utf-8")
        (self.kod / "uygulama.py").write_text("x = 1\n", encoding="utf-8")
        for d in (self.harita, self.kod):
            _g(d, "init", "-q")
            _g(d, "config", "user.name", "t")
            _g(d, "config", "user.email", "t@t")
            _g(d, "add", "-A")
            _g(d, "commit", "-q", "-m", "ilk")
        self.ayar = yukle(self.harita)

    def test_ayri_depo(self) -> None:
        self.assertTrue(git.ayri_depo(self.harita, self.kod))
        self.assertFalse(git.ayri_depo(self.kod, self.kod))

    def test_harita_kendi_deposuna(self) -> None:
        (self.harita / "yol-haritasi" / "Roadmap.md").write_text("b\n", encoding="utf-8")
        (self.kod / "uygulama.py").write_text("x = 2\n", encoding="utf-8")
        sha = kos.harita_commit(self.ayar, _M(), "yh gece")  # type: ignore[arg-type]
        self.assertTrue(sha)
        self.assertIn("T-1", _g(self.harita, "log", "-1", "--format=%s"))
        self.assertNotIn("Roadmap.md", _g(self.harita, "status", "--porcelain"))
        self.assertIn("uygulama.py", _g(self.kod, "status", "--porcelain"))  # kod deposuna dokunmadı

    def test_tek_depoda_yok(self) -> None:
        (self.harita / ".yolharitasi.toml").write_text('[proje]\nad = "t"\nkod = "T"\n', encoding="utf-8")
        self.assertIsNone(kos.harita_commit(yukle(self.harita), _M(), "yh gece"))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
