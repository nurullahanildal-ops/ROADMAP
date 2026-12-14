import json
import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_json(self):
        self.assertEqual(json.loads(Path("veri.json").read_text(encoding="utf-8")), {'ad': 'yol-haritasi', 'surum': 3, 'etiketler': ['motor', 'kos'], 'sahip': {'ad': 'ekip', 'aktif': True}})  # noqa: E501
