import unittest

from limit import doldu

T = 1_000_000


class Kabul(unittest.TestCase):
    def test_esikte(self):
        self.assertEqual(doldu({"five_hour": {"used_percentage": 99, "resets_at": T + 60}}, T), ("five_hour", T + 60))

    def test_altinda(self):
        self.assertIsNone(doldu({"five_hour": {"used_percentage": 98.9, "resets_at": T + 60}}, T))

    def test_suresi_gecmis(self):
        self.assertIsNone(doldu({"five_hour": {"used_percentage": 100, "resets_at": T}}, T))
        self.assertIsNone(doldu({"five_hour": {"used_percentage": 100, "resets_at": T - 5}}, T))

    def test_eksik_alan(self):
        satir = {"a": {"used_percentage": None, "resets_at": T + 9}, "b": {"resets_at": T + 9},
                 "c": {"used_percentage": 100}, "d": {"used_percentage": 100, "resets_at": T + 9}}
        self.assertEqual(doldu(satir, T), ("d", T + 9))

    def test_en_gec(self):
        satir = {"five_hour": {"used_percentage": 100, "resets_at": T + 60},
                 "seven_day": {"used_percentage": 99.5, "resets_at": T + 9000},
                 "opus": {"used_percentage": 20, "resets_at": T + 99999}}
        self.assertEqual(doldu(satir, T), ("seven_day", T + 9000))

    def test_esik_parametresi(self):
        self.assertEqual(doldu({"x": {"used_percentage": 95, "resets_at": T + 1}}, T, esik=95), ("x", T + 1))

    def test_bos(self):
        self.assertIsNone(doldu({}, T))
