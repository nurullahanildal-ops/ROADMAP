"""EKO-CKR-6d: uçtan uca — harita kökü kod kökünden ayrı; `yh init` ve commit haritaya, kod deposuna yh dosyası girmez."""

from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import cli, git, kos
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


class UzakHaritaUcTanUca(unittest.TestCase):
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
        (self.kod / "uygulama.py").write_text("x = 1\n", encoding="utf-8")
        _g(self.kod, "init", "-q")
        _g(self.kod, "add", "-A")
        _g(self.kod, "commit", "-q", "-m", "ilk")

    def test_init_haritaya_yazar_koda_dokunmaz(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = cli.main(["--kok", str(self.harita), "init"])
        self.assertEqual(rc, 0)
        self.assertTrue((self.harita / "yol-haritasi").is_dir())
        self.assertEqual(sorted(p.name for p in self.kod.iterdir() if p.name != ".git"), ["uygulama.py"])
        self.assertEqual(_g(self.kod, "status", "--porcelain"), "")

    def test_harita_kendi_deposuna_commit(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            cli.main(["--kok", str(self.harita), "init"])
        _g(self.harita, "init", "-q")
        _g(self.harita, "config", "user.name", "t")
        _g(self.harita, "config", "user.email", "t@t")
        _g(self.harita, "add", "-A")
        _g(self.harita, "commit", "-q", "-m", "ilk")
        (self.harita / "yol-haritasi" / "Roadmap.md").write_text("degisti\n", encoding="utf-8")
        (self.kod / "uygulama.py").write_text("x = 2\n", encoding="utf-8")
        ayar = yukle(self.harita)
        self.assertTrue(git.ayri_depo(self.harita, self.kod))
        self.assertEqual(ayar.kod_kok, self.kod)
        self.assertTrue(kos.harita_commit(ayar, _M(), "yh gece"))  # type: ignore[arg-type]
        self.assertNotIn("Roadmap.md", _g(self.harita, "status", "--porcelain"))
        self.assertEqual(_g(self.kod, "status", "--porcelain").split(), ["M", "uygulama.py"])


if __name__ == "__main__":
    unittest.main()
