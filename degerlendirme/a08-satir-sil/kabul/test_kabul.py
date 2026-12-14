import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_liste(self):
        satirlar = [s for s in Path("liste.txt").read_text(encoding="utf-8").splitlines() if s.strip()]
        self.assertEqual(satirlar, ['elma', 'kiraz', 'erik', 'ayva', 'incir'])
