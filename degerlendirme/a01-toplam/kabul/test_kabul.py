import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_toplam(self):
        self.assertEqual(Path("toplam.txt").read_text(encoding="utf-8").strip(), "726")
