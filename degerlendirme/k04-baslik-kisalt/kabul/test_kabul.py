import random
import unittest

from baslik import kisalt


class Kabul(unittest.TestCase):
    def test_kisa(self):
        self.assertEqual(kisalt("kısa başlık", 60), "kısa başlık")
        self.assertEqual(kisalt("abcde", 5), "abcde")

    def test_kelime(self):
        self.assertEqual(kisalt("aaa bbb ccc ddd", 10), "aaa bbb…")

    def test_alinti(self):
        self.assertEqual(kisalt('Sorgu "uzun alıntı burada biter" sonra', 20), "Sorgu…")

    def test_parantez(self):
        self.assertEqual(kisalt("Madde (çok uzun parantez içi) son", 18), "Madde…")

    def test_kapanmis_parantez_kalir(self):
        self.assertEqual(kisalt("a (b) cccc dddd eeee", 12), "a (b) cccc…")

    def test_kose_tirnak(self):
        self.assertEqual(kisalt("Karar «iki taraf da haklı» sonra", 15), "Karar…")

    def test_bosluksuz(self):
        self.assertEqual(kisalt("abcdefghijkl", 5), "abcd…")

    def test_bastan_acik(self):
        self.assertEqual(kisalt('"abc def ghi"', 8), '"abc de…')

    def test_uzunluk(self):
        r = random.Random(7)
        harf = "ab (\"«») "
        for _ in range(500):
            s = "".join(r.choice(harf) for _ in range(r.randint(0, 40)))
            n = r.randint(2, 30)
            self.assertLessEqual(len(kisalt(s, n)), n, (s, n))
