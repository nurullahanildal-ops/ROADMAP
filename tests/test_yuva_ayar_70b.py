"""MOT-KOS-70b: yuvada ayar: kasa ana kökten, kod ve doğrulama iş ağacından; işaretsiz worktree etkilenmez."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import is_agaci
from yolharitasi.ayar import yukle


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class YuvaAyarTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.kok = Path(self._t.name).resolve() / "ana"
        self.kok.mkdir()
        g(self.kok, "init", "-q", "-b", "main")
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "t"\nkod = "T"\n', encoding="utf-8")
        (self.kok / ".gitignore").write_text(".yh-is/\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-q", "-m", "ilk")

    def test_yuva_kasa_ana_kod_agac(self) -> None:
        wt = is_agaci.ac(self.kok, "T-1").resolve()
        a = yukle(wt)
        self.assertEqual(a.kok, self.kok)
        self.assertEqual(a.is_agaci, wt)
        self.assertEqual(a.kod_kok, wt)
        self.assertEqual(a.harita, self.kok / "yol-haritasi")
        self.assertEqual(a.durum_dizini, self.kok / "yol-haritasi" / "_durum")
        self.assertFalse(a.salt_okuma)

    def test_normal_kok_degismez(self) -> None:
        a = yukle(self.kok)
        self.assertIsNone(a.is_agaci)
        self.assertEqual(a.kod_kok, a.kok)

    def test_isaretsiz_worktree_etkilenmez(self) -> None:
        wt = Path(self._t.name).resolve() / "diger"
        g(self.kok, "worktree", "add", "-q", "-b", "diger", str(wt), "HEAD")
        a = yukle(wt)
        self.assertEqual(a.kok, wt)
        self.assertIsNone(a.is_agaci)
        self.assertEqual(a.harita, wt / "yol-haritasi")


if __name__ == "__main__":
    unittest.main()
