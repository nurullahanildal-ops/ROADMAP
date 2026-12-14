import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_ad(self):
        self.assertFalse(Path("eski_ad.md").exists())
        self.assertEqual(Path("yeni_ad.md").read_text(encoding="utf-8").replace("\r\n", "\n"), '# Toplantı notu\n\n- karar: yedek motor yalnız S/M işte\n- sorumlu: koşu\n')  # noqa: E501
