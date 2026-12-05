"""MOT-BAS-121: kişiye verilen kopyalama komutu PowerShell sözdiziminde (ders önlemi)."""

import tempfile
import unittest
from pathlib import Path

from yolharitasi import elle_komut


class KopyalaKomutuTesti(unittest.TestCase):
    def test_bash_yolu_windows_olur(self) -> None:
        self.assertEqual(elle_komut.windows_yolu("/c/Depo/x/a.md"), "C:\\Depo\\x\\a.md")
        self.assertEqual(elle_komut.windows_yolu("C:/Depo/x"), "C:\\Depo\\x")

    def test_komut_powershell_bicimi(self) -> None:
        komut = elle_komut.kopyala_komutu("/c/Depo/yh/.yh-taslak/SKILL.md", "C:/Depo/yh/.claude/skills/a/SKILL.md")
        self.assertEqual(len(komut.splitlines()), 1)  # EKL-KUR-11: soru alanı tek satır
        satirlar = komut.split("; ")
        self.assertEqual(len(satirlar), 3)
        self.assertTrue(satirlar[0].startswith("New-Item -ItemType Directory -Force 'C:\\Depo\\yh\\.claude\\skills\\a'"))
        self.assertIn("Copy-Item -Force 'C:\\Depo\\yh\\.yh-taslak\\SKILL.md'", satirlar[1])
        self.assertEqual(satirlar[2], "Test-Path 'C:\\Depo\\yh\\.claude\\skills\\a\\SKILL.md'")

    def test_uretilen_komutta_bash_kalintisi_yok(self) -> None:
        komut = elle_komut.kopyala_komutu("/c/a b/x.md", "/c/hedef/y.md")
        self.assertEqual(elle_komut.bash_kalintisi(komut), [])

    def test_ders_belirtisi_yakalanir(self) -> None:
        kotu = "mkdir -p /c/Depo/yh/.claude/skills/a && cp /c/tmp/SKILL.md /c/Depo/yh/.claude/skills/a/"
        self.assertEqual(set(elle_komut.bash_kalintisi(kotu)), {"mkdir -p", "&&", "/c/ biçimli yol", "cp"})

    def test_tek_tirnak_kacar(self) -> None:
        komut = elle_komut.kopyala_komutu("C:/a/o'n.md", "C:/b/o'n.md")
        self.assertIn("'C:\\a\\o''n.md'", komut)


class DosyaGeldiMiTesti(unittest.TestCase):
    def test_kisi_yaptim_dedi_dosya_yok(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            kaynak = Path(d, "k.md")
            kaynak.write_text("x", encoding="utf-8")
            hedef = Path(d, "alt", "k.md")
            self.assertFalse(elle_komut.dosya_geldi_mi(kaynak, hedef))
            hedef.parent.mkdir()
            hedef.write_text("y", encoding="utf-8")
            self.assertFalse(elle_komut.dosya_geldi_mi(kaynak, hedef))
            hedef.write_text("x", encoding="utf-8")
            self.assertTrue(elle_komut.dosya_geldi_mi(kaynak, hedef))


if __name__ == "__main__":
    unittest.main()
