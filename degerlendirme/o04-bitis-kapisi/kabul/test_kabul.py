import unittest

from kapi import eksikler

KANIT = "py -m unittest: Ran 12 tests in 0.3s\n\nOK"


class Kabul(unittest.TestCase):
    def test_tam(self):
        self.assertEqual(eksikler(["motor/a.py", "tests/test_a.py", "CHANGELOG.md"], KANIT, "M", {}), [])

    def test_hepsi_eksik(self):
        self.assertEqual(eksikler(["motor/a.py"], "elle denendi", "XL", {}),
                         ["test değişmedi", "kanıtta test izi yok", "CHANGELOG değişmedi", "araştırma yok"])

    def test_windows_yolu(self):
        self.assertEqual(eksikler(["motor\\x\\a.py", ".\\tests\\t.py", "./CHANGELOG.md"], KANIT, "S", {}), [])
        self.assertEqual(eksikler(["motor\\x\\a.py"], KANIT, "S", {}), ["test değişmedi", "CHANGELOG değişmedi"])

    def test_py_olmayan(self):
        self.assertEqual(eksikler(["motor/README.md"], "", "S", {}), [])

    def test_paralel_ozet(self):
        self.assertEqual(eksikler(["motor/a.py", "tests/t.py", "CHANGELOG.md"], "tam takım: 4417 OK (473 sn)", "M", {}), [])

    def test_tekil_ran(self):
        self.assertEqual(eksikler(["motor/a.py", "tests/t.py", "CHANGELOG.md"], "Ran 1 test in 0.1s\nOK", "M", {}), [])

    def test_dusen_kanit(self):
        self.assertIn("kanıtta test izi yok",
                      eksikler(["motor/a.py", "tests/t.py", "CHANGELOG.md"], "Ran 3 tests\nFAILED (failures=1)", "M", {}))

    def test_arastirma(self):
        self.assertEqual(eksikler(["docs/x.md"], "", "L", {"arastirma": "  "}), ["araştırma yok"])
        self.assertEqual(eksikler(["docs/x.md"], "", "l", {"arastirma": "hafiza/not.md"}), [])
        self.assertEqual(eksikler(["docs/x.md"], "", "M", {}), [])
