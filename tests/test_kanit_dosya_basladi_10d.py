"""MOT-SRG-10d (F-0038): çıktı dosyasının varlığı tek başına "bitti" sayılmaz (dosya = başladı)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, olay
from yolharitasi.hata import YhHata
from yolharitasi.kanit import yalniz_dosya_engeli

NOT = "alanlar/Backend-Çekirdek/Ses yolu.md"


class YalnizDosyaEngeliTest(unittest.TestCase):
    def test_test_isteyen_madde_yalniz_dosyayla_engellenir(self) -> None:
        self.assertIn("dosya = başladı", yalniz_dosya_engeli("Rapor yazıcı, test", ["dosya"], False))

    def test_baska_kanit_varsa_gecer(self) -> None:
        for turler in (["dosya", "test"], ["commit", "dosya"], ["dosya", "ölçüm"], ["kişi"]):
            with self.subTest(turler=turler):
                self.assertEqual(yalniz_dosya_engeli("Rapor yazıcı, test", turler, False), "")

    def test_dogrulama_komutu_varsa_gecer(self) -> None:
        self.assertEqual(yalniz_dosya_engeli("Rapor yazıcı, test", ["dosya"], True), "")

    def test_test_istemeyen_madde_gecer(self) -> None:
        self.assertEqual(yalniz_dosya_engeli("Belgeyi güncelle", ["dosya"], False), "")


class BittiDosyaBasladiTest(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        metin = self.not_metni(NOT).replace("**2** Node yolunu kapat", "**2** Node yolunu kapat, test")
        self.not_yaz(NOT, metin)
        (self.ayar.kok / "rapor.md").write_text("çıktı\n", encoding="utf-8")

    def test_yalniz_dosya_reddedilir(self) -> None:
        with self.assertRaisesRegex(YhHata, "dosya = başladı"):
            islem.bitti(self.ayar, "be-ses-2", "dosya: rapor.md")
        self.assertNotEqual(self.harita().madde("be-ses-2").kutu, "x")
        son = olay.oku(self.ayar.durum_dizini)[-1]
        self.assertEqual(son["olay"], "bitti_reddi")
        self.assertIn("dosya = başladı", son["neden"])

    def test_dosya_ve_test_kapanir(self) -> None:
        islem.bitti(self.ayar, "be-ses-2", "dosya: rapor.md; test 4/4")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "x")


if __name__ == "__main__":
    unittest.main()
