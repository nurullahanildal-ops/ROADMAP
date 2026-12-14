import unittest

from komut import ayir


class Kabul(unittest.TestCase):
    def test_duz(self):
        self.assertEqual(ayir("py -3.12 araç.py"), ["py", "-3.12", "araç.py"])

    def test_cok_bosluk(self):
        self.assertEqual(ayir("  opencode   run  "), ["opencode", "run"])

    def test_cift_tirnak(self):
        self.assertEqual(ayir('"C:\\Program Files\\op\\op.exe" run'), ["C:\\Program Files\\op\\op.exe", "run"])

    def test_tek_tirnak(self):
        self.assertEqual(ayir("'D:\\a b\\c.exe' --x 1"), ["D:\\a b\\c.exe", "--x", "1"])

    def test_ters_bolu(self):
        self.assertEqual(ayir("C:\\araclar\\op.exe run"), ["C:\\araclar\\op.exe", "run"])

    def test_bos(self):
        self.assertEqual(ayir(""), [])
        self.assertEqual(ayir("   "), [])
