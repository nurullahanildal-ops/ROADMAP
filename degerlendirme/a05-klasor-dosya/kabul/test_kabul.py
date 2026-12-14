import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_ozet(self):
        satirlar = Path("rapor/ozet.md").read_text(encoding="utf-8").splitlines()
        self.assertEqual(satirlar[0].strip(), "# Özet")
        self.assertEqual(satirlar[1].strip(), "py dosyası: 4")
