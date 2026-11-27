import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from yolharitasi import vsix
from yolharitasi.hata import YhHata


class VsixTest(unittest.TestCase):
    def test_uret_icerik_ve_ayni_bayt(self):
        with tempfile.TemporaryDirectory() as t:
            a = vsix.uret(Path(t) / "a")
            b = vsix.uret(Path(t) / "b")
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as z:
                ad = z.namelist()
                self.assertIn("extension.vsixmanifest", ad)
                self.assertIn("[Content_Types].xml", ad)
                self.assertIn("extension/package.json", ad)
                self.assertIn("extension/extension.js", ad)
                self.assertEqual(json.loads(z.read("extension/package.json"))["name"], "yh-harita")

    def test_kur_onaysiz_calistirmaz(self):
        cagri = []
        s = vsix.kur(Path("x.vsix"), False, cagri.append, code="code")
        self.assertEqual(cagri, [])
        self.assertIn("kişiye sorulur", s)

    def test_kur_ve_kaldir_onayli(self):
        cagri = []
        vsix.kur(Path("x.vsix"), True, lambda c: cagri.append(c) or 0, code="code")
        vsix.kaldir(vsix.KAYNAK, True, lambda c: cagri.append(c) or 0, code="code")
        self.assertEqual(cagri[0][1], "--install-extension")
        self.assertEqual(cagri[1], ["code", "--uninstall-extension", "yh.yh-harita"])

    def test_hata(self):
        with self.assertRaises(YhHata):
            vsix.kur(Path("x"), True, lambda c: 1, code="code")


if __name__ == "__main__":
    unittest.main()
