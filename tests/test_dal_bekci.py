"""`yh dal-bekci` birim testleri: tara, çakışma uyarısı, test kapılı güvenli merge, kirli worktree koruma."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_mod
from yolharitasi import dal_bekci


def _git(kok: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *args], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


def _repo_kur(kok: Path) -> ayar_mod.Ayar:
    _git(kok, "init", "-b", "main")
    _git(kok, "config", "user.email", "test@varez.local")
    _git(kok, "config", "user.name", "Test")
    (kok / "app.py").write_text("VAL = 1\n", encoding="utf-8")
    (kok / ".yolharitasi.toml").write_text(
        'bicim = 1\n\n[proje]\nad = "T"\nkod = "T"\nharita = "yol-haritasi"\n',
        encoding="utf-8",
    )
    (kok / "yol-haritasi").mkdir()
    _git(kok, "add", ".")
    _git(kok, "commit", "-m", "ilk")
    return ayar_mod.yukle(kok)


class DalBekciTesti(unittest.TestCase):
    def test_tara_cakisma_ve_guvenli_tasi(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            ay = _repo_kur(kok)

            # 1) Temiz dal (test geçer -> main'e arşiv etiketiyle taşınır)
            _git(kok, "switch", "-c", "yh/dal/temiz")
            (kok / "yeni.py").write_text("OK = True\n", encoding="utf-8")
            _git(kok, "add", "yeni.py")
            _git(kok, "commit", "-m", "yeni modul")
            _git(kok, "switch", "main")

            # Çakışma denetimi yeni.py üzerinde uyarı vermeli
            uy = dal_bekci.cakisma_denetle(ay, ["yeni.py"])
            self.assertEqual(len(uy), 1)
            self.assertEqual(uy[0]["dal"], "yh/dal/temiz")

            rapor = dal_bekci.tara(ay)
            self.assertEqual(len(rapor["birlesmemis"]), 1)
            self.assertTrue(rapor["birlesmemis"][0]["cakisma_yok"])

            # Test kalınca main'e dokunmaz
            kaldi = dal_bekci.tasi(ay, "yh/dal/temiz", test_komut='py -3 -c "import sys; sys.exit(1)"', uygula=True)
            self.assertEqual(kaldi["sonuclar"][0]["durum"], "test_kaldi")
            self.assertFalse((kok / "yeni.py").exists())

            # Test geçince main'e taşınır + arşiv etiketi alınır
            ok = dal_bekci.tasi(ay, "yh/dal/temiz", test_komut='py -3 -c "import sys; sys.exit(0)"', uygula=True)
            self.assertEqual(ok["sonuclar"][0]["durum"], "tasindi")
            self.assertTrue((kok / "yeni.py").exists())
            etiketler = _git(kok, "tag", "--list", "yh/arsiv/*")
            self.assertIn("yh-dal-temiz", etiketler)

    def test_cakisan_dal_ve_kirli_worktree_korunur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            ay = _repo_kur(kok)

            # Çakışan dal
            _git(kok, "switch", "-c", "yh/dal/cakisma")
            (kok / "app.py").write_text("VAL = 99\n", encoding="utf-8")
            _git(kok, "commit", "-am", "dal degisikligi")
            _git(kok, "switch", "main")
            (kok / "app.py").write_text("VAL = 2\n", encoding="utf-8")
            _git(kok, "commit", "-am", "main degisikligi")

            sonuc = dal_bekci.tasi(ay, "yh/dal/cakisma", uygula=True)
            self.assertEqual(sonuc["sonuclar"][0]["durum"], "cakisma")
            self.assertEqual((kok / "app.py").read_text(encoding="utf-8").strip(), "VAL = 2")

            # Kirli worktree kaldırılmamalı, temiz birleşmiş kaldırılmalı
            wt_kirli = kok / "wt-kirli"
            wt_temiz = kok / "wt-temiz"
            _git(kok, "worktree", "add", "-b", "dal-kirli", str(wt_kirli), "main")
            (wt_kirli / "app.py").write_text("DIRTY = 1\n", encoding="utf-8")
            _git(kok, "worktree", "add", "-b", "dal-temiz", str(wt_temiz), "main")

            tem = dal_bekci.temizle_agac(ay, uygula=True)
            self.assertTrue(wt_kirli.exists())
            self.assertFalse(wt_temiz.exists())
            kaldirilan_norm = {Path(p).resolve() for p in tem["kaldirilan"]}
            self.assertIn(wt_temiz.resolve(), kaldirilan_norm)


if __name__ == "__main__":
    unittest.main()
