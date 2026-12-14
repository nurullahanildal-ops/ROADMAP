import unittest

from kanit import duzeltme_yeri


class Kabul(unittest.TestCase):
    def test_duz(self):
        self.assertEqual(duzeltme_yeri("düzeltme: docs/TASARIM.md:42"), ("docs/TASARIM.md", 42))

    def test_bosluklu(self):
        self.assertEqual(duzeltme_yeri("düzeltme: yol-haritasi/alanlar/Ana not.md:12"),
                         ("yol-haritasi/alanlar/Ana not.md", 12))

    def test_ters_tirnak(self):
        self.assertEqual(duzeltme_yeri("düzeltme: `alanlar/Yeni madde.md:7`"), ("alanlar/Yeni madde.md", 7))

    def test_windows(self):
        self.assertEqual(duzeltme_yeri("düzeltme: C:\\VAREZ\\yol haritası\\not.md:5"),
                         ("C:\\VAREZ\\yol haritası\\not.md", 5))

    def test_cok_satir(self):
        metin = "test 4/4 OK\ndüzeltme: a b/c d.md:3\nkalan: 2:9"
        self.assertEqual(duzeltme_yeri(metin), ("a b/c d.md", 3))

    def test_yok(self):
        self.assertIsNone(duzeltme_yeri("test 4/4 OK"))
        self.assertIsNone(duzeltme_yeri("düzeltme: satırsız.md"))
