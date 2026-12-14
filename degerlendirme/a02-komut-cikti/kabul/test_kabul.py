import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_cikti(self):
        self.assertEqual(Path("cikti.txt").read_text(encoding="utf-8").strip(), "fbc1ca28327db4ba")
