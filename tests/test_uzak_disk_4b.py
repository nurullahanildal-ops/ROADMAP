"""MOT-KOS-105b (K-0269): `[kos] is_klasoru` verilirse iş ağaçları ana diskte değil o klasörde açılır; öntanım kapalı,
klasör yoksa yaratılmaz, eski `.yh-is` ağaçları silinmez ve temizlikte görülür."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import is_agaci


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class IsKlasoruTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        kok_ust = Path(self._t.name)
        self.kok = kok_ust / "Örnek Proje"
        self.kok.mkdir()
        self.disk = kok_ust / "ikinci-disk"
        g(self.kok, "init", "-q", "-b", "main")
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / "a.txt").write_text("a\n", encoding="utf-8")
        (self.kok / ".gitignore").write_text(".yh-is/\n.yolharitasi.toml\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-q", "-m", "ilk")

    def _ayar(self, deger: str) -> None:
        (self.kok / ".yolharitasi.toml").write_text(f'[kos]\nis_klasoru = "{deger}"\n', encoding="utf-8")

    def test_ontanim_kapali(self) -> None:
        self.assertIsNone(is_agaci.is_klasoru(self.kok))
        self.assertEqual(is_agaci.yol(self.kok, "X-1"), self.kok / ".yh-is" / "x-1")
        (self.kok / ".yolharitasi.toml").write_text('[kos]\nis_klasoru = "  "\n', encoding="utf-8")
        self.assertIsNone(is_agaci.is_klasoru(self.kok))

    def test_ayarli_klasorde_acilir(self) -> None:
        self.disk.mkdir()
        self._ayar(self.disk.as_posix())
        wt = is_agaci.ac(self.kok, "MOT-KOS-1")
        self.assertEqual(wt.parent.parent, self.disk)
        self.assertIn("proje-", wt.parent.name)
        self.assertTrue(wt.parent.name.isascii())
        self.assertFalse((self.kok / ".yh-is").exists())  # ana diske hiçbir şey yazılmadı
        self.assertEqual(g(wt, "rev-parse", "--abbrev-ref", "HEAD"), "yh/is/MOT-KOS-1")
        self.assertEqual(is_agaci.isaret_oku(wt)["kod"], "MOT-KOS-1")  # type: ignore[index]
        self.assertEqual(is_agaci.listele(self.kok), [wt])
        r = is_agaci.kapat(self.kok, "MOT-KOS-1")
        self.assertEqual(r["durum"], "kapandi")
        self.assertFalse(wt.exists())

    def test_goreli_yol_koke_gore(self) -> None:
        (self.kok / "dis").mkdir()
        self._ayar("dis")
        self.assertEqual(is_agaci.is_klasoru(self.kok), self.kok / "dis")
        self.assertEqual(is_agaci.yol(self.kok, "X-1").parent.parent, self.kok / "dis")

    def test_klasor_yoksa_yaratilmaz(self) -> None:
        self._ayar(self.disk.as_posix())
        with self.assertRaises(is_agaci.IsAgaciHata):
            is_agaci.ac(self.kok, "X-2")
        self.assertFalse(self.disk.exists())
        self.assertEqual(g(self.kok, "branch", "--list", "yh/is/X-2"), "")

    def test_iki_proje_ayni_ad_cakismaz(self) -> None:
        self.disk.mkdir()
        self._ayar(self.disk.as_posix())
        baska = Path(self._t.name) / "b" / self.kok.name
        baska.mkdir(parents=True)
        (baska / ".yolharitasi.toml").write_text(
            (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8"), encoding="utf-8"
        )
        self.assertNotEqual(is_agaci.dizin(self.kok), is_agaci.dizin(baska))

    def test_eski_agac_silinmez_ve_gorulur(self) -> None:
        eski = is_agaci.ac(self.kok, "X-3", simdi=100.0)  # ayar yokken .yh-is altında
        self.disk.mkdir()
        self._ayar(self.disk.as_posix())
        self.assertTrue(eski.exists())  # ayar verilince taşınmaz, silinmez
        yeni = is_agaci.ac(self.kok, "X-4")
        self.assertEqual(set(is_agaci.listele(self.kok)), {eski, yeni})
        r = is_agaci.bayat_temizle(self.kok, simdi=100.0 + is_agaci.BAYAT_SN + 1, canli={"X-4"})
        self.assertEqual([x["kod"] for x in r], ["X-3"])
        self.assertFalse(eski.exists())
        self.assertTrue(yeni.exists())

    def test_eski_agac_kapat_ile_kapanir(self) -> None:
        eski = is_agaci.ac(self.kok, "X-5")
        self.disk.mkdir()
        self._ayar(self.disk.as_posix())
        self.assertEqual(is_agaci.kapat(self.kok, "X-5")["durum"], "kapandi")
        self.assertFalse(eski.exists())

    def test_commitsiz_is_ezilmez(self) -> None:
        self.disk.mkdir()
        self._ayar(self.disk.as_posix())
        wt = is_agaci.ac(self.kok, "X-6")
        (wt / "yeni.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(is_agaci.kapat(self.kok, "X-6")["durum"], "kaldi")
        self.assertTrue((wt / "yeni.txt").exists())


if __name__ == "__main__":
    unittest.main()
