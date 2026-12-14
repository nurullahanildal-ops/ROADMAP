"""MOT-KOS-71a: iş dalı birleştirme: temiz birleşim, çakışmada dal korunur, kırılan doğrulamada geri alma, ihlal izi."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import is_agaci, is_birlestir, koruma
from yolharitasi.ayar import yukle


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


NOT = """# Alan

- [ ] T-1 Bir iş #^t-1
  dogrulama:: `{komut}`
"""


class BirlestirTesti(unittest.TestCase):
    def kur(self, komut: str = "python -c pass") -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.kok = Path(self._t.name).resolve() / "ana"
        (self.kok / "yol-haritasi" / "alanlar" / "A").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.kok)], check=True)
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "t"\nkod = "T"\n', encoding="utf-8")
        (self.kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        (self.kok / "a.txt").write_text("bir\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-q", "-m", "ilk")
        self.ayar = yukle(self.kok)

    def is_yap(self, ad: str, icerik: str) -> None:
        wt = is_agaci.ac(self.kok, "T-1")
        (wt / ad).write_text(icerik, encoding="utf-8")
        g(wt, "add", ".")
        g(wt, "commit", "-q", "-m", "T-1 is")

    def test_temiz_birlesim(self) -> None:
        self.kur()
        self.is_yap("b.txt", "x\n")
        from unittest import mock

        with mock.patch.object(is_birlestir, "_komutlar", return_value=[]):
            r = is_birlestir.birlestir(self.ayar, "T-1")
        self.assertEqual(r["durum"], "birlesti")
        self.assertTrue((self.kok / "b.txt").exists())
        self.assertEqual(len(g(self.kok, "rev-list", "--merges", "HEAD").splitlines()), 1)
        self.assertEqual(g(self.kok, "branch", "--list", "yh/is/T-1"), "")
        self.assertFalse(is_agaci.yol(self.kok, "T-1").exists())

    def test_cakisma_dal_korunur(self) -> None:
        self.kur()
        self.is_yap("a.txt", "iki\n")
        (self.kok / "a.txt").write_text("uc\n", encoding="utf-8")
        g(self.kok, "commit", "-qam", "ana")
        once = g(self.kok, "rev-parse", "HEAD")
        r = is_birlestir.birlestir(self.ayar, "T-1")
        self.assertEqual(r["durum"], "cakisma")
        self.assertEqual(r["dosyalar"], ["a.txt"])
        self.assertEqual(g(self.kok, "rev-parse", "HEAD"), once)
        self.assertEqual(g(self.kok, "status", "--porcelain", "-uno"), "")
        self.assertNotEqual(g(self.kok, "branch", "--list", "yh/is/T-1"), "")
        from yolharitasi import ara, dosya_tahmin

        self.assertIn("a.txt", dosya_tahmin.gercek_oku(self.ayar)["T-1"])
        self.assertTrue(any("sırada" in s or "seri" in s for s in ara.oku(self.ayar, "T-1")))

    def test_cakisma_ara_kaydi_kimlikle_adlanir(self) -> None:
        """Paket ara kaydı `ara.oku(ayar, m.id)` ile okur: çakışma kaydı kodla (T-1) değil kimlikle (t-1) adlanmalı.
        Windows harf ayırmadığından kodla yazılan kayıt burada da okunur; dosya adı kıyaslanır."""
        from tests import ornek
        from yolharitasi import ara, islem

        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.kok = ornek.kur(Path(self._t.name).resolve() / "ana")
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.kok)], check=True)
        g(self.kok, "config", "user.email", "t@t")
        g(self.kok, "config", "user.name", "t")
        (self.kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\nyol-haritasi/_durum/\n", encoding="utf-8")
        (self.kok / "a.txt").write_text("bir\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-qm", "ilk")
        self.ayar = yukle(self.kok)
        m = next(iter(islem._yukle(self.ayar).maddeler.values()))
        kimlik, kod = m.id, m.kod
        self.assertNotEqual(kimlik, kod)
        wt = is_agaci.ac(self.kok, kod)
        (wt / "a.txt").write_text("iki\n", encoding="utf-8")
        g(wt, "commit", "-qam", "is")
        (self.kok / "a.txt").write_text("uc\n", encoding="utf-8")
        g(self.kok, "commit", "-qam", "ana")
        self.assertEqual(is_birlestir.birlestir(self.ayar, kod)["durum"], "cakisma")
        self.assertEqual(sorted(p.name for p in ara.ara_dizini(self.ayar).iterdir()), [ara.ara_yolu(self.ayar, kimlik).name])

    def test_cakisma_madde_yoksa_ara_kaydi_kodla(self) -> None:
        from yolharitasi import ara

        self.kur()
        self.is_yap("a.txt", "iki\n")
        (self.kok / "a.txt").write_text("uc\n", encoding="utf-8")
        g(self.kok, "commit", "-qam", "ana")
        self.assertEqual(is_birlestir.birlestir(self.ayar, "T-1")["durum"], "cakisma")
        self.assertEqual([p.name for p in ara.ara_dizini(self.ayar).iterdir()], ["T-1.md"])

    def test_kirilan_dogrulama_geri_alinir(self) -> None:
        self.kur()
        self.is_yap("b.txt", "x\n")
        from unittest import mock

        kotu = ["python -c \"raise SystemExit(1)\""]
        with mock.patch.object(is_birlestir, "_komutlar", return_value=kotu), mock.patch("yolharitasi.islem.sorun") as s:
            r = is_birlestir.birlestir(self.ayar, "T-1")
        self.assertEqual(r["durum"], "kirildi")
        self.assertEqual(r["geri"], "geri alındı")
        self.assertFalse((self.kok / "b.txt").exists())
        self.assertEqual(s.call_args.args[3], "engel")
        self.assertNotEqual(g(self.kok, "branch", "--list", "yh/is/T-1"), "")

    def test_ihlal_izi_surucu_birlesimini_tanir(self) -> None:
        self.kur()
        once = koruma.git_durumu(self.ayar)
        self.is_yap("b.txt", "x\n")
        from unittest import mock

        with mock.patch.object(is_birlestir, "_komutlar", return_value=[]):
            is_birlestir.birlestir(self.ayar, "T-1")
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once))
        (self.kok / "c.txt").write_text("c\n", encoding="utf-8")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-qm", "elle")
        self.assertIsNone(koruma.ihlal_izi(self.ayar, once))  # düz ileri commit (2026-12-10) ihlal değil
        g(self.kok, "reset", "-q", "--hard", "HEAD~1")
        self.assertIsNotNone(koruma.ihlal_izi(self.ayar, once))

    def test_dal_yok_ve_bos(self) -> None:
        self.kur()
        self.assertEqual(is_birlestir.birlestir(self.ayar, "T-9")["durum"], "yok")
        is_agaci.ac(self.kok, "T-1")
        self.assertEqual(is_birlestir.birlestir(self.ayar, "T-1")["durum"], "bos")


if __name__ == "__main__":
    unittest.main()
