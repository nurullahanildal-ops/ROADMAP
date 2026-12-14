import unittest

from ozet import ozet


class Kabul(unittest.TestCase):
    def test_tekil(self):
        self.assertEqual(ozet("..\n----\nRan 1 test in 0.01s\n\nOK\n"), {"kosan": 1, "basarili": True, "dusen": 0})

    def test_ok_atlanan(self):
        self.assertEqual(ozet("Ran 12 tests in 1.2s\n\nOK (skipped=3)\n"), {"kosan": 12, "basarili": True, "dusen": 0})

    def test_dusen(self):
        cikti = "test_OK_degil ... FAIL\n----\nRan 5 tests in 0.1s\n\nFAILED (failures=2, errors=1)\n"
        self.assertEqual(ozet(cikti), {"kosan": 5, "basarili": False, "dusen": 3})

    def test_atlanan_dusen_sayilmaz(self):
        self.assertEqual(ozet("Ran 4 tests in 0.1s\n\nFAILED (errors=1, skipped=2, expected failures=1)\n"),
                         {"kosan": 4, "basarili": False, "dusen": 1})

    def test_son_kosu(self):
        cikti = "Ran 3 tests in 0.1s\n\nOK\n...\nRan 7 tests in 0.2s\n\nFAILED (failures=1)\n"
        self.assertEqual(ozet(cikti), {"kosan": 7, "basarili": False, "dusen": 1})

    def test_yok(self):
        self.assertIsNone(ozet("hiç test yok, OK"))
