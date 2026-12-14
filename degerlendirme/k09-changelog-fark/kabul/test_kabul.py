import unittest

from changelog import yayimlanmamis_degisti as degisti

ESKI = """# Değişiklikler

## [Yayımlanmamış]

### Eklendi
- a

## [0.1.0]
- eski kayıt
"""


class Kabul(unittest.TestCase):
    def test_bolum_degisti(self):
        self.assertTrue(degisti(ESKI, ESKI.replace("- a\n", "- a\n- b\n")))

    def test_eski_surum_degisti(self):
        self.assertFalse(degisti(ESKI, ESKI.replace("eski kayıt", "eski kayıt düzeltildi")))

    def test_bosluk_farki(self):
        self.assertFalse(degisti(ESKI, ESKI.replace("- a\n", "- a   \n\n\n")))

    def test_unreleased(self):
        eski = "## [Unreleased]\n- x\n"
        self.assertTrue(degisti(eski, "## [unreleased]\n- x\n- y\n"))
        self.assertFalse(degisti(eski, "## [UNRELEASED]\n- x\n"))

    def test_yenide_yok(self):
        self.assertFalse(degisti(ESKI, "# boş\n"))

    def test_eskide_yok(self):
        self.assertTrue(degisti("# boş\n", "## [Yayımlanmamış]\n- ilk\n"))
        self.assertFalse(degisti("# boş\n", "## [Yayımlanmamış]\n\n## [0.1.0]\n"))

    def test_dosya_sonu(self):
        self.assertTrue(degisti("## [Yayımlanmamış]\n- a", "## [Yayımlanmamış]\n- a\n- c"))
