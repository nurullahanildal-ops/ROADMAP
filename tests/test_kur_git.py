"""MOT-BAS-36b: keşif git durumu satırı, kurulum planı düğmeleri ve araç kurulum sorusu."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import kesif, kur_git, toplama_arac


def _git(kok: Path, *arg: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *arg],
        cwd=kok, check=True, capture_output=True,
    )


def _bul(var: set[str]):
    return lambda k: f"C:/bin/{k}" if k in var else None


HEPSI = {"git", "git-town", "uvx", "npx"}


@unittest.skipIf(shutil.which("git") is None, "git yok")
class KurGitTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.kok = Path(self._tmp.name) / "proje"
        self.kok.mkdir()
        _git(self.kok, "init", "-q", "-b", "main")
        (self.kok / "a.py").write_text("x = 1\n", encoding="utf-8")
        _git(self.kok, "add", ".")
        _git(self.kok, "commit", "-q", "-m", "ilk")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _dugme(self, var: set[str] = HEPSI) -> dict[str, dict]:
        d = kur_git.git_durumu(self.kok)
        return {s["konu"]: s for s in kur_git.dugmeler(d, toplama_arac.denetle(_bul(var)))}

    def test_temiz_tek_dal_uzaksiz(self) -> None:
        d = kur_git.git_durumu(self.kok)
        self.assertEqual((d["dal"], d["dal_sayisi"], d["kaydedilmemis"], d["uzaklar"]), ("main", 1, 0, []))
        satir = kur_git.git_satiri(d)
        self.assertIn("dal main (1 dal)", satir)
        self.assertIn("uzak depo yok", satir)
        self.assertEqual(list(self._dugme()), ["uzak"], "yalnız uzak depo sorusu")

    def test_kaydedilmemis_dal_stash_dugmeleri(self) -> None:
        _git(self.kok, "branch", "yan")
        (self.kok / "a.py").write_text("x = 2\n", encoding="utf-8")
        _git(self.kok, "stash", "-q")
        (self.kok / "b.py").write_text("y = 1\n", encoding="utf-8")
        d = kur_git.git_durumu(self.kok)
        self.assertEqual((d["dal_sayisi"], d["stash"], d["kaydedilmemis"]), (2, 1, 1))
        self.assertIn("stash 1", kur_git.git_satiri(d))
        dg = self._dugme()
        self.assertIn("kaydedilmemis", dg)
        self.assertIn("dallar", dg)
        for s in dg.values():
            self.assertIn(s["oneri"], s["secenekler"], "öneri gerçek seçeneklerden biri")
            self.assertGreaterEqual(len(s["secenekler"]), 2)

    def test_uzak_onde_push_sorusu_ag_yok(self) -> None:
        uzak = Path(self._tmp.name) / "uzak.git"
        _git(Path(self._tmp.name), "init", "-q", "--bare", str(uzak))
        _git(self.kok, "remote", "add", "origin", str(uzak))
        _git(self.kok, "push", "-q", "-u", "origin", "main")
        (self.kok / "c.py").write_text("z = 1\n", encoding="utf-8")
        _git(self.kok, "add", ".")
        _git(self.kok, "commit", "-q", "-m", "iki")
        d = kur_git.git_durumu(self.kok)
        self.assertEqual((d["izleme"], d["onde"], d["geride"]), ("origin/main", 1, 0))
        self.assertIn("önde 1 · geride 0", kur_git.git_satiri(d))
        dg = self._dugme()
        self.assertIn("push", dg)
        self.assertNotIn("uzak", dg)

    def test_arac_sorusu_kurmaz_git_yoksa_kur_oner(self) -> None:
        dg = self._dugme({"git", "uvx"})
        a = dg["arac"]
        self.assertIn("git-town, npx", a["soru"])
        self.assertEqual(a["oneri"], "Kurma, gerekince sor")
        self.assertTrue(any("winget install git-town" in k for k in a["kurulum"]))
        self.assertEqual(self._dugme(set())["arac"]["oneri"], "Kur (adımları göster, onayımla)")
        self.assertNotIn("arac", self._dugme())

    def test_kesif_satirlari_ve_projeye_yazmaz(self) -> None:
        once = sorted(p.name for p in self.kok.iterdir())
        metin = kesif.kesif(self.kok)
        self.assertIn("**Git:** dal main", metin)
        self.assertIn("**Kurulum düğmeleri**", metin)
        self.assertEqual(sorted(p.name for p in self.kok.iterdir()), once, "keşif projeye yazmaz")
        self.assertLessEqual(len(metin.encode("utf-8")), 3072)


class DepoYokTesti(unittest.TestCase):
    def test_depo_degil(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = kur_git.git_durumu(Path(t))
            self.assertEqual(kur_git.git_satiri(d), "**Git:** depo yok")
            self.assertEqual(kur_git.dugmeler(d, toplama_arac.denetle(_bul(HEPSI))), [])
            self.assertIn("git temiz", kur_git.dugme_satirlari([])[0])


if __name__ == "__main__":
    unittest.main()
