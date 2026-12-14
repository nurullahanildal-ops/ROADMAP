import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_sayi(self):
        self.assertEqual(Path("satir.txt").read_text(encoding="utf-8").strip(), "137")
