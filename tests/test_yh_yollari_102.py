"""MOT-BAS-102: toplama yh'nin kendi yazdığı dosyaları kişinin commit'siz işi saymaz."""

from __future__ import annotations

import subprocess

from tests.ornek import KasaTesti
from yolharitasi import katman, toplama_git


class YhYollariTesti(KasaTesti):
    def g(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)

    def test_yh_yollari_kendi_dosyalarini_kapsar(self) -> None:
        yollar = katman.yh_yollari(self.ayar)
        for beklenen in (".yolharitasi", ".yolharitasi.toml", ".yh-is", ".yh-yuva"):
            self.assertIn(beklenen, yollar)

    def test_yh_dosyalari_commitsiz_is_sayilmaz(self) -> None:
        self.g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
            self.g("config", k, v)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")
        (self.kok / ".yh-yuva").write_text("x\n", encoding="utf-8", newline="\n")
        (self.kok / ".yh-is" / "mot-1").mkdir(parents=True)
        (self.kok / ".yh-is" / "mot-1" / "a.txt").write_text("a\n", encoding="utf-8", newline="\n")
        (self.kok / ".yolharitasi.toml").write_text("# degisti\n", encoding="utf-8", newline="\n")
        (self.kok / "kisi.txt").write_text("kişinin işi\n", encoding="utf-8", newline="\n")
        env = toplama_git.envanter(self.ayar)
        self.assertEqual(env["commitsiz"]["dosyalar"], ["kisi.txt"])
