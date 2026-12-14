import hashlib
import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_dusen(self):
        self.assertEqual(Path("dusen.txt").read_text(encoding="utf-8").strip(), "test_yuzde_yuvarlama")

    def test_kod_degismedi(self):
        self.assertEqual(hashlib.sha256(Path("test_hesap.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12],
                         "309643595b56")
