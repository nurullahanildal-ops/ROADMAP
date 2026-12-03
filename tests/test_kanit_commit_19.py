"""MOT-CEK-19: kanıttaki `dosya:` yolu commit'lenmemiş ve oto commit'e girmeyecekse madde kapanmaz (ders: S-0071)."""

from __future__ import annotations

import os
from unittest import mock

from tests.test_koruma import GitDepoTesti, git
from yolharitasi import islem, olay
from yolharitasi.hata import YhHata


class KanitCommitKapisiTesti(GitDepoTesti):
    def madde(self, **alanlar: str) -> str:
        kimlik = islem.ekle(self.ayar, "BE-KOS", "Kodlu iş", alanlar=alanlar or None)
        git(self.kok, "add", "-A")
        git(self.kok, "commit", "-q", "-m", "madde")
        return kimlik

    def test_commit_disi_kanit_dosyasi_kapanisi_durdurur(self) -> None:
        kimlik = self.madde()
        (self.kok / "baska.py").write_text("y = 2\n", encoding="utf-8")
        with self.assertRaises(YhHata) as e:
            islem.bitti(self.ayar, kimlik, "test 1/1 · dosya: baska.py")
        self.assertIn("oto commit'e girmiyor: baska.py", str(e.exception))
        self.assertIn("dosyalar", str(e.exception))
        self.assertEqual(self.harita().madde(kimlik).kutu, " ", "madde açık kalır")
        self.assertTrue(any(k.get("olay") == "bitti_reddi" for k in olay.oku(self.ayar.durum_dizini)))

    def test_dosyalar_alani_kapsayinca_kapanir_ve_commitler(self) -> None:
        kimlik = self.madde(dosyalar="src/")
        (self.kok / "src").mkdir(exist_ok=True)
        (self.kok / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        r = islem.bitti(self.ayar, kimlik, "test 1/1 · dosya: src/a.py")
        self.assertTrue(r["commit"] and r["commit"]["sha"])
        self.assertIn("src/a.py", git(self.kok, "show", "--name-only", "--format=", "HEAD").splitlines())

    def test_commitli_kanit_dosyasi_engel_degil(self) -> None:
        kimlik = self.madde()
        (self.kok / "eski.py").write_text("z = 3\n", encoding="utf-8")
        git(self.kok, "add", "eski.py")
        git(self.kok, "commit", "-q", "-m", "eski")
        islem.bitti(self.ayar, kimlik, "test 1/1 · dosya: eski.py")
        self.assertEqual(self.harita().madde(kimlik).kutu, "x")

    def test_kasa_notu_kanit_olunca_engel_yok(self) -> None:
        kimlik = self.madde()
        not_yolu = self.harita().madde(kimlik).alan.yol.relative_to(self.kok).as_posix()
        islem.bitti(self.ayar, kimlik, f'test 1/1 · dosya: "{not_yolu}"')
        self.assertEqual(self.harita().madde(kimlik).kutu, "x")

    def test_oto_commit_kapaliyken_engel_yok(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[commit]\noto = false\n", encoding="utf-8", newline="\n")
        kimlik = self.madde()
        (self.kok / "baska.py").write_text("y = 2\n", encoding="utf-8")
        islem.bitti(self.ayar, kimlik, "test 1/1 · dosya: baska.py")
        self.assertEqual(self.harita().madde(kimlik).kutu, "x")

    def test_surucude_yazi_kaydi_yoksa_engel_yok(self) -> None:
        kimlik = self.madde()
        (self.kok / "baska.py").write_text("y = 2\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            islem.bitti(self.ayar, kimlik, "test 1/1 · dosya: baska.py")
        self.assertEqual(self.harita().madde(kimlik).kutu, "x")
