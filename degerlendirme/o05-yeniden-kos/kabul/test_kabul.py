import unittest
from collections import Counter

from yeniden import kos


class Sahte:
    def __init__(self, plan):
        self.plan = {m: list(s) for m, s in plan.items()}
        self.cagri = []

    def __call__(self, m):
        self.cagri.append(m)
        s = self.plan[m].pop(0) if self.plan[m] else False
        if s == "istisna":
            raise RuntimeError("çöktü")
        return s


class Kabul(unittest.TestCase):
    def test_yeniden_yok(self):
        s = Sahte({"a": [True], "b": [False, True]})
        self.assertEqual(kos(["a", "b"], s, 0), {"gecti": ["a"], "kararsiz": [], "dustu": ["b"]})
        self.assertEqual(s.cagri, ["a", "b"])

    def test_kararsiz(self):
        s = Sahte({"a": [False, True], "b": [True], "c": [False, False, False]})
        self.assertEqual(kos(["a", "b", "c"], s, 2), {"gecti": ["b"], "kararsiz": ["a"], "dustu": ["c"]})
        self.assertEqual(Counter(s.cagri), Counter({"a": 2, "b": 1, "c": 3}))

    def test_ilk_tur_once(self):
        s = Sahte({"a": [False, True], "b": [True], "c": [False, True]})
        kos(["a", "b", "c"], s, 1)
        self.assertEqual(s.cagri[:3], ["a", "b", "c"])

    def test_sira(self):
        s = Sahte({"z": [False, False, True], "y": [False, True], "x": [False]})
        self.assertEqual(kos(["z", "y", "x"], s, 2), {"gecti": [], "kararsiz": ["z", "y"], "dustu": ["x"]})

    def test_istisna(self):
        s = Sahte({"a": ["istisna", True], "b": ["istisna", "istisna"], "c": [True]})
        self.assertEqual(kos(["a", "b", "c"], s, 1), {"gecti": ["c"], "kararsiz": ["a"], "dustu": ["b"]})

    def test_negatif(self):
        with self.assertRaises(ValueError):
            kos(["a"], Sahte({"a": [True]}), -1)
