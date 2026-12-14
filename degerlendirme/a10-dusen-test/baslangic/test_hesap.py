import unittest

import hesap


class HesapTesti(unittest.TestCase):
    def test_topla(self):
        self.assertEqual(hesap.topla(2, 3), 5)

    def test_carp(self):
        self.assertEqual(hesap.carp(4, 5), 20)

    def test_ortalama(self):
        self.assertEqual(hesap.ortalama([1, 2, 3, 6]), 3)

    def test_yuzde_yuvarlama(self):
        self.assertEqual(hesap.yuzde(1, 8), 12.5)

    def test_fark(self):
        self.assertEqual(hesap.fark(3, 10), 7)
