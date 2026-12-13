import unittest
from pathlib import Path


class Kabul(unittest.TestCase):
    def test_todo(self):
        satirlar = [s.strip() for s in Path("todo.txt").read_text(encoding="utf-8").splitlines() if s.strip()]
        self.assertEqual(satirlar, ['ayar.py', 'kapi.py', 'motor.py'])
