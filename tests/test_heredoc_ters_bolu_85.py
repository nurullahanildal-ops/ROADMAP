"""Önlem MOT-BAS-85: pakete yazılan komut bash'te ters bölü yutulmasın (heredoc / çift tırnak dersi)."""
import unittest
from pathlib import Path, PureWindowsPath
from unittest import mock

from yolharitasi import kos


class TersBoluOnlem(unittest.TestCase):
    def test_yh_komutundaki_kok_ileri_egik_cizgili(self):
        ayar = mock.Mock(kok=PureWindowsPath(r"C:\Projeler\yol-haritasi"))
        with mock.patch.object(kos, "Path", PureWindowsPath):
            s = kos.kok_satiri(ayar)
        komut = s.split("yh = ", 1)[1]
        self.assertIn("--kok C:/Projeler/yol-haritasi", komut)
        self.assertNotIn("\\", komut)

    def test_ders_cozumu_korunur(self):
        d = Path(__file__).resolve().parent.parent / "yol-haritasi" / "hafiza" / "Heredoc ve çift tırnakta ters bölü yarılanır.md"
        self.assertIn("<<'EOF'", d.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
