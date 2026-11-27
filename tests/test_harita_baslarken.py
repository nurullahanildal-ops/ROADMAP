import json
import unittest

from yolharitasi import vsix

ADIMLAR = ["yh.kur", "yh.anlat", "yh.ac", "yh.sur"]


class BaslarkenTest(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((vsix.KAYNAK / "package.json").read_text(encoding="utf-8"))

    def test_yuruyus_dort_adim(self):
        w = self.p["contributes"]["walkthroughs"]
        self.assertEqual(len(w), 1)
        self.assertEqual([s["id"] for s in w[0]["steps"]], ADIMLAR)

    def test_adim_alanlari_ve_medya_dosyasi_var(self):
        for s in self.p["contributes"]["walkthroughs"][0]["steps"]:
            self.assertTrue(s["title"] and s["description"])
            self.assertTrue((vsix.KAYNAK / s["media"]["markdown"]).is_file(), s["id"])

    def test_vsix_medyayi_tasir(self):
        import tempfile
        import zipfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(vsix.uret(Path(t))) as z:
            self.assertIn("extension/media/kur.md", z.namelist())
            self.assertIn("text/markdown", z.read("[Content_Types].xml").decode())


if __name__ == "__main__":
    unittest.main()
