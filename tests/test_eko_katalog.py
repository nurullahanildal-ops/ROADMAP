"""EKO-CKR-1a: sürümlü şema ve doğrulayıcı."""

from __future__ import annotations

import tomllib
import unittest

from yolharitasi.eko import sema


class SemaTestleri(unittest.TestCase):
    def test_dokuz_tur(self) -> None:
        self.assertEqual(
            set(sema.TURLER), {"proje", "makine", "ajan", "skill", "mcp", "hook", "model", "sorun", "varlik"}
        )
        self.assertEqual(sema.BICIM, 1)

    def test_gecerli_toml_belgesi(self) -> None:
        belge = tomllib.loads(
            'bicim = 1\n[[proje]]\nad = "Çekirdek Ürün"\netiketler = ["a", "b"]\n'
            '[[hook]]\nad = "kanca"\nolay = "UserPromptSubmit"\nacik = true\n'
            '[[sorun]]\nid = "S-1"\nbaslik = "x"\n'
        )
        self.assertEqual(sema.dogrula(belge), [])

    def test_bicim_eksik_ve_yanlis(self) -> None:
        self.assertIn("bicim eksik", sema.dogrula({}))
        self.assertTrue(any("desteklenmiyor" in h for h in sema.dogrula({"bicim": 2})))
        self.assertTrue(any("tam sayı" in h for h in sema.dogrula({"bicim": True})))
        self.assertTrue(any("tam sayı" in h for h in sema.dogrula({"bicim": "1"})))

    def test_belge_tablo_degil(self) -> None:
        self.assertEqual(sema.dogrula([]), ["belge tablo olmalı"])

    def test_bilinmeyen_tablo_ve_alan(self) -> None:
        h = sema.dogrula({"bicim": 1, "gezegen": [], "proje": [{"ad": "a", "renk": "mavi"}]})
        self.assertTrue(any("bilinmeyen tablo: gezegen" in x for x in h))
        self.assertTrue(any("bilinmeyen alan: renk" in x for x in h))

    def test_tablo_liste_olmali(self) -> None:
        h = sema.dogrula({"bicim": 1, "proje": {"ad": "a"}})
        self.assertTrue(any("kayıt listesi" in x for x in h))

    def test_zorunlu_alan_eksik(self) -> None:
        self.assertTrue(any("zorunlu alan eksik: olay" in x for x in sema.kayit_dogrula("hook", {"ad": "k"})))
        self.assertTrue(any("zorunlu alan eksik: id" in x for x in sema.kayit_dogrula("sorun", {"baslik": "b"})))

    def test_tur_hatalari(self) -> None:
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": 5}))
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "a", "etiketler": "x"}))
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "a", "etiketler": [1]}))
        self.assertTrue(sema.kayit_dogrula("hook", {"ad": "a", "olay": "o", "acik": 1}))
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "  "}))

    def test_bilinmeyen_tur_ve_kayit_tipi(self) -> None:
        self.assertEqual(sema.kayit_dogrula("uzay", {}), ["bilinmeyen tür: uzay"])
        self.assertTrue(sema.kayit_dogrula("proje", "x"))

    def test_kisisel_yol_reddedilir(self) -> None:
        for kotu in (
            "C:\\Users\\biri\\proje",
            "d:/is/proje",
            "\\\\sunucu\\paylasim",
            "/home/biri/x",
            "/Users/biri/x",
            "~/proje",
            "bak: C:\\temp\\x",
        ):
            with self.subTest(kotu=kotu):
                self.assertTrue(
                    any("kişisel yol" in h for h in sema.kayit_dogrula("proje", {"ad": "a", "aciklama": kotu}))
                )
        self.assertTrue(any("kişisel yol" in h for h in sema.kayit_dogrula("proje", {"ad": "a", "etiketler": ["~/x"]})))

    def test_yol_ayraci_ad_icinde_olmaz(self) -> None:
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "a/b"}))
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "a\\b"}))

    def test_duz_metin_kisisel_yol_sayilmaz(self) -> None:
        self.assertEqual(sema.kayit_dogrula("proje", {"ad": "a", "aciklama": "ve/veya 3/4 oran, Users tablosu"}), [])


if __name__ == "__main__":
    unittest.main()
