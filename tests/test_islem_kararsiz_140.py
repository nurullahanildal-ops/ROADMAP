"""MOT-BAS-140 önlem: kararsız test maddesinde dosyalar:: yalnız test dosyasıysa uyarı."""

from __future__ import annotations

import unittest

from yolharitasi import islem


class KararsizDosyaUyariTesti(unittest.TestCase):
    def test_yalniz_test_dosyasi_uyarir(self) -> None:
        self.assertIn("yalnız test", islem.kararsiz_dosya_uyari("Kararsız test: esdongu yarışı", "tests/test_a.py"))
        self.assertTrue(islem.kararsiz_dosya_uyari("X tam testte kalıyor", "tests/a.py, tests\\b.py"))

    def test_kaynak_modul_varsa_susar(self) -> None:
        self.assertEqual("", islem.kararsiz_dosya_uyari("Kararsız test", "tests/test_a.py,motor/yolharitasi/a.py"))

    def test_kararsiz_degilse_ya_dosya_yoksa_susar(self) -> None:
        self.assertEqual("", islem.kararsiz_dosya_uyari("Yeni test ekle", "tests/test_a.py"))
        self.assertEqual("", islem.kararsiz_dosya_uyari("Kararsız test", ""))


if __name__ == "__main__":
    unittest.main()
