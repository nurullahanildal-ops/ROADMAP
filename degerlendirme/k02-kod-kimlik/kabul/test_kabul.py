import unittest

from kimlik import kimlik

M = [{"kimlik": "k1", "kod": "MOT-KOS-12"}, {"kimlik": "k2", "kod": "EKO-DSK-3"}, {"kimlik": "EKO-DSK-3x", "kod": "k1"}]


class Kabul(unittest.TestCase):
    def test_kimlik(self):
        self.assertEqual(kimlik(M, "k2"), "k2")

    def test_kod(self):
        self.assertEqual(kimlik(M, "MOT-KOS-12"), "k1")

    def test_kod_kucuk_harf(self):
        self.assertEqual(kimlik(M, "eko-dsk-3"), "k2")

    def test_bosluk(self):
        self.assertEqual(kimlik(M, "  MOT-KOS-12 "), "k1")
        self.assertEqual(kimlik(M, " k2"), "k2")

    def test_kimlik_once(self):
        self.assertEqual(kimlik(M, "k1"), "k1")

    def test_yok(self):
        self.assertIsNone(kimlik(M, "YOK-1"))
        self.assertIsNone(kimlik(M, ""))
