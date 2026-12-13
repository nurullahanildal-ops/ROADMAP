import unittest

from surec import canli_mi, durum_harfi


class Kabul(unittest.TestCase):
    def test_duz(self):
        self.assertEqual(durum_harfi("123 (python) S 1 123"), "S")

    def test_bosluklu_ad(self):
        self.assertEqual(durum_harfi("123 (web sunucu) R 1 123"), "R")

    def test_parantezli_ad(self):
        self.assertEqual(durum_harfi("77 (a) R (b) S 1 1"), "S")

    def test_zombi_olu(self):
        self.assertFalse(canli_mi("9 (x) Z 1 9"))
        self.assertFalse(canli_mi("9 (x y) X 1 9"))

    def test_canli(self):
        self.assertTrue(canli_mi("9 (x) S 1 9"))
        self.assertTrue(canli_mi("9 (x) D 1 9"))

    def test_yok(self):
        self.assertFalse(canli_mi(None))
