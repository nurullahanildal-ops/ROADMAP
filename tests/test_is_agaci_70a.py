"""MOT-KOS-70a: iş ağacı yaşam döngüsü: aç, işaretle, kapat, bayat temizlik; ana ağaca ve stash'e dokunmaz."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import is_agaci


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class IsAgaciTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.kok = Path(self._t.name)
        g(self.kok, "init", "-q", "-b", "main")
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / "a.txt").write_text("a\n", encoding="utf-8")
        (self.kok / ".gitignore").write_text(".yh-is/\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-q", "-m", "ilk")

    def test_ac_dal_ve_isaret(self) -> None:
        wt = is_agaci.ac(self.kok, "MOT-KOS-1", simdi=100.0)
        self.assertEqual(wt, self.kok / ".yh-is" / "mot-kos-1")
        self.assertEqual(g(wt, "rev-parse", "--abbrev-ref", "HEAD"), "yh/is/MOT-KOS-1")
        self.assertEqual(g(wt, "rev-parse", "HEAD"), g(self.kok, "rev-parse", "HEAD"))
        self.assertEqual(is_agaci.isaret_oku(wt)["kod"], "MOT-KOS-1")  # type: ignore[index]
        self.assertEqual(g(self.kok, "status", "--porcelain"), "")  # .yh-is ignore'da

    def test_ikinci_ac_hata(self) -> None:
        is_agaci.ac(self.kok, "X-1")
        with self.assertRaises(is_agaci.IsAgaciHata):
            is_agaci.ac(self.kok, "X-1")

    def test_kapat_temiz_ag_ve_dal_kalkar(self) -> None:
        wt = is_agaci.ac(self.kok, "X-2")
        r = is_agaci.kapat(self.kok, "X-2")
        self.assertEqual(r["durum"], "kapandi")
        self.assertFalse(wt.exists())
        self.assertEqual(g(self.kok, "branch", "--list", "yh/is/X-2"), "")

    def test_kapat_commitli_dal_kalir(self) -> None:
        wt = is_agaci.ac(self.kok, "X-3")
        (wt / "b.txt").write_text("b\n", encoding="utf-8")
        g(wt, "add", "b.txt")
        g(wt, "commit", "-q", "-m", "is")
        r = is_agaci.kapat(self.kok, "X-3")
        self.assertEqual(r["durum"], "kapandi")
        self.assertIn("dal kaldı", r["neden"])
        self.assertNotEqual(g(self.kok, "branch", "--list", "yh/is/X-3"), "")

    def test_kapat_commitsiz_is_ezilmez(self) -> None:
        wt = is_agaci.ac(self.kok, "X-4")
        (wt / "c.txt").write_text("c\n", encoding="utf-8")
        r = is_agaci.kapat(self.kok, "X-4")
        self.assertEqual(r["durum"], "kaldi")
        self.assertTrue((wt / "c.txt").exists())

    def test_bayat_temizlik(self) -> None:
        eski = is_agaci.ac(self.kok, "E-1", simdi=0.0)
        taze = is_agaci.ac(self.kok, "T-1", simdi=0.0)
        canli = is_agaci.ac(self.kok, "C-1", simdi=0.0)
        is_agaci.isaretle(self.kok, "T-1", simdi=9000.0)
        r = is_agaci.bayat_temizle(self.kok, simdi=10000.0, sure=3600, canli={"c-1"})
        self.assertEqual([x["kod"] for x in r], ["E-1"])
        self.assertFalse(eski.exists())
        self.assertTrue(taze.exists())
        self.assertTrue(canli.exists())

    def test_isaretsiz_ag_bayat(self) -> None:
        wt = is_agaci.ac(self.kok, "N-1")
        (wt / is_agaci.ISARET).unlink()
        r = is_agaci.bayat_temizle(self.kok)
        self.assertEqual(r[0]["durum"], "kapandi")

    def test_bayat_kirli_ag_yerinde(self) -> None:
        wt = is_agaci.ac(self.kok, "K-1", simdi=0.0)
        (wt / "x.txt").write_text("x", encoding="utf-8")
        r = is_agaci.bayat_temizle(self.kok, simdi=99999.0, sure=10)
        self.assertEqual(r[0]["durum"], "kaldi")
        self.assertTrue(wt.exists())

    def test_ana_agac_ve_stash_degismez(self) -> None:
        (self.kok / "a.txt").write_text("degisti\n", encoding="utf-8")
        g(self.kok, "stash", "-q")
        (self.kok / "a.txt").write_text("yeni\n", encoding="utf-8")
        once = (g(self.kok, "status", "--porcelain"), g(self.kok, "stash", "list"), g(self.kok, "rev-parse", "HEAD"))
        is_agaci.ac(self.kok, "S-1", simdi=0.0)
        is_agaci.kapat(self.kok, "S-1")
        is_agaci.ac(self.kok, "S-2", simdi=0.0)
        is_agaci.bayat_temizle(self.kok, simdi=1e9)
        sonra = (g(self.kok, "status", "--porcelain"), g(self.kok, "stash", "list"), g(self.kok, "rev-parse", "HEAD"))
        self.assertEqual(once, sonra)
        self.assertEqual((self.kok / "a.txt").read_text(encoding="utf-8"), "yeni\n")

    def test_gitignore_is_agaci(self) -> None:
        depo = Path(__file__).resolve().parent.parent
        self.assertIn(".yh-is/", (depo / ".gitignore").read_text(encoding="utf-8").splitlines())


if __name__ == "__main__":
    unittest.main()
