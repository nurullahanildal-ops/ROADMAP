"""MOT-BAS-36b, MOT-DVR-6a: keşif git durumu satırı, kurulum planı düğmeleri ve araç kurulum sorusu."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kesif, kur_git, saglayici, toplama_arac


def _git(kok: Path, *arg: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *arg],
        cwd=kok, check=True, capture_output=True,
    )


def _bul(var: set[str]):
    return lambda k: f"C:/bin/{k}" if k in var else None


HEPSI = {"git", "uvx", "npx"}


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
        self.assertIn("Eksik araç: npx.", a["soru"])
        self.assertEqual(a["oneri"], "Kurma, gerekince sor")
        self.assertTrue(any("Node.js" in k for k in a["kurulum"]))
        self.assertEqual(self._dugme(set())["arac"]["oneri"], "Kur (adımları göster, onayımla)")
        self.assertNotIn("arac", self._dugme())

    def test_sade_depoda_risk_parcasi_yok(self) -> None:
        satir = kur_git.git_satiri(kur_git.git_durumu(self.kok))
        for s in ("submodule", "LFS", "index.lock", "worktree", "başka oturum"):
            self.assertNotIn(s, satir)

    def test_altmodul_cekilmis_ve_cekilmemis(self) -> None:
        (self.kok / ".gitmodules").write_text(
            '[submodule "a"]\n\tpath = dis/a b\n\turl = ../a\n[submodule "c"]\n\tpath = dis/c\n\turl = ../c\n',
            encoding="utf-8",
        )
        (self.kok / "dis" / "c" / ".git").mkdir(parents=True)
        d = kur_git.git_durumu(self.kok)
        self.assertEqual(d["altmodul"], {"sayi": 2, "bos": 1})
        self.assertIn("submodule 2 (1 çekilmemiş)", kur_git.git_satiri(d))

    def test_lfs_deseni_alt_klasorde(self) -> None:
        (self.kok / "veri").mkdir()
        (self.kok / "veri" / ".gitattributes").write_text(
            "# *.x filter=lfs\n*.bin filter=lfs diff=lfs merge=lfs -text\n*.py text\n", encoding="utf-8"
        )
        d = kur_git.git_durumu(self.kok)
        self.assertEqual(d["lfs"]["desen"], 1)
        self.assertIn("LFS 1 desen", kur_git.git_satiri(d))

    def test_index_kilidi_yasi_ve_silinmez(self) -> None:
        kilit = self.kok / ".git" / "index.lock"
        kilit.write_bytes(b"")
        d = kur_git.git_durumu(self.kok, simdi=kilit.stat().st_mtime + 600)
        self.assertEqual(d["index_kilidi"], 10)
        self.assertIn("index.lock var (10 dk)", kur_git.git_satiri(d))
        self.assertTrue(kilit.exists())

    def test_yabanci_worktree_ve_canli_yh_agaci(self) -> None:
        ust = Path(self._tmp.name)
        _git(self.kok, "worktree", "add", "-q", "-b", "yan", str(ust / "yan"))
        _git(self.kok, "worktree", "add", "-q", "-b", "kayip", str(ust / "kayip"))
        _git(self.kok, "worktree", "lock", str(ust / "yan"))
        shutil.rmtree(ust / "kayip")
        _git(self.kok, "worktree", "add", "-q", "-b", "yh/is/X-1", str(ust / "is"))
        (ust / "is" / ".yh-yuva").write_text(json.dumps({"kod": "X-1", "son": time.time()}), encoding="utf-8")
        d = kur_git.git_durumu(self.kok)
        self.assertEqual(d["agaclar"], {"yabanci": 2, "kilitli": 1, "kayip": 1, "canli_is": 1})
        satir = kur_git.git_satiri(d)
        self.assertIn("yabancı worktree 2 (1 kilitli, 1 klasörü yok)", satir)
        self.assertIn("1 canlı yh iş ağacı", satir)
        self.assertEqual(kur_git.git_durumu(ust / "is")["agaclar"]["yabanci"], 2, "ana ağaç yabancı sayılmaz")
        bayat = kur_git.git_durumu(self.kok, simdi=time.time() + 7 * 3600)
        self.assertEqual(bayat["agaclar"]["canli_is"], 0)

    def test_baska_oturum_kendisi_ve_eskisi_sayilmaz(self) -> None:
        ayar = Path(self._tmp.name) / "ayar"
        dizin = ayar / "projects" / saglayici.proje_adi(self.kok.resolve())
        dizin.mkdir(parents=True)
        for ad in ("ben", "baska", "eski"):
            (dizin / f"{ad}.jsonl").write_text("{}\n", encoding="utf-8")
        once = time.time() - 2 * kur_git.OTURUM_TAZE_SN
        os.utime(dizin / "eski.jsonl", (once, once))
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(ayar), "CLAUDE_CODE_SESSION_ID": "ben"}):
            d = kur_git.git_durumu(self.kok)
        self.assertEqual(d["oturum"], 1)
        self.assertIn("başka oturum olabilir: 1 Claude kaydı son 30 dk", kur_git.git_satiri(d))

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
