"""Harita.html yedeği: MOT-HRT-2d."""
import os
import tempfile
import unittest
from pathlib import Path

from yolharitasi import harita_sayfa


class SayfaTesti(unittest.TestCase):
    def test_veri_gomulu_ve_kapanis_kacirilir(self):
        s = harita_sayfa.html({"a": "</script><b>"})
        self.assertIn('id="veri"', s)
        self.assertNotIn('src="kokpit.js"', s)
        self.assertIn("kokpitHtml", s)
        self.assertNotIn("</script><b>", s)
        self.assertIn(r"<\/script><b>", s)

    def test_eksik_betik_satiri(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "harita.html").write_text("<html></html>", encoding="utf-8")
            (Path(d) / "kokpit.js").write_text("1", encoding="utf-8")
            with self.assertRaises(ValueError):
                harita_sayfa.html({}, Path(d))

    def test_acildi_adres(self):
        a = harita_sayfa.ac(Path("x.html"), lambda u: True)
        self.assertTrue(a.startswith("file:///") and "açılamadı" not in a)

    def test_acilamazsa_adres_yazar(self):
        for acici in (lambda u: False, lambda u: 1 / 0):
            a = harita_sayfa.ac(Path("x.html"), acici)
            self.assertIn("file:///", a)
            self.assertIn("açılamadı", a)

    def test_testlerde_gercek_tarayici_acilmaz(self):
        """MOT-BAS-100: testler gerçek tarayıcı açıyordu; ortam ve modül açıcısı etkisiz kalır."""
        import webbrowser
        from unittest import mock
        self.assertEqual(os.environ.get("YH_TARAYICI"), "0")
        self.assertIsNot(harita_sayfa.ACICI, webbrowser.open)
        with mock.patch.object(webbrowser, "open") as gercek:
            harita_sayfa.ac(Path("x.html"))
            harita_sayfa.ac(Path("x.html"), harita_sayfa.ACICI)
        gercek.assert_not_called()


if __name__ == "__main__":
    unittest.main()
