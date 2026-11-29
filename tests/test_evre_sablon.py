"""yazilim şablonundaki kategori evreleri ve evre_profil tablosu (MOT-CEK-15c)."""

import unittest

from yolharitasi.ayar import sablon_oku
from yolharitasi.dogrula import EVRELER


class EvreSablonTesti(unittest.TestCase):
    def test_kategori_evreleri_gecerli(self) -> None:
        s = sablon_oku("yazilim")
        kat = {k["kod"]: k for k in s["kategori"]}
        self.assertEqual(kat["UI"]["evre"], "yuzey")
        self.assertTrue(kat["UI"]["surekli"])
        self.assertEqual(kat["VER"]["evre"], "temel")
        for k in s["kategori"]:
            self.assertIn(k.get("evre", "cekirdek"), EVRELER)

    def test_evre_profilleri(self) -> None:
        prof = sablon_oku("yazilim")["evre_profil"]
        self.assertEqual(set(prof), {"mobil", "web", "cli", "kütüphane", "oyun"})
        kodlar = {k["kod"] for k in sablon_oku("yazilim")["kategori"]}
        for ad, p in prof.items():
            for kod, ev in p["evre"].items():
                self.assertIn(kod, kodlar, ad)
                self.assertIn(ev, EVRELER, ad)
            self.assertTrue(set(p["surekli"]) <= kodlar, ad)
        self.assertEqual(prof["web"]["surekli"], ["UI"])
        self.assertEqual(prof["cli"]["surekli"], [])


if __name__ == "__main__":
    unittest.main()
