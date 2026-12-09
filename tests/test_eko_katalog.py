"""EKO-CKR-1a: sürümlü şema ve doğrulayıcı; EKO-CKR-1c: makine kaydı."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli
from yolharitasi.eko import katalog, sema
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine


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


class MakineKatalogTestleri(unittest.TestCase):
    def test_belgeden_kayit(self) -> None:
        b = tomllib.loads('bicim = 1\n[[makine]]\nad = "ana"\nrol = "ana"\nyetenekler = ["gpu"]\n[[makine]]\nad = "ikinci"\n')
        k = katalog.belgelerden([("a.toml", b)])
        self.assertEqual(k.hatalar, ())
        self.assertEqual([m.ad for m in k.makineler], ["ana", "ikinci"])
        ana = k.bul("ana")
        assert ana is not None
        self.assertEqual(ana.yetenekler, ("gpu",))
        self.assertIsNone(k.bul("yok"))
        self.assertEqual([m.ad for m in k.yetenekliler("gpu")], ["ana"])

    def test_bozuk_kayit_tek_kayitta_kalir(self) -> None:
        b = {"bicim": 1, "makine": [{"ad": "iyi"}, {"rol": "adsız"}, {"ad": "kotu", "aciklama": "C:\\x"}, {"ad": "iyi"}]}
        k = katalog.belgelerden([("a.toml", b)])
        self.assertEqual([m.ad for m in k.makineler], ["iyi"])
        self.assertEqual(len(k.hatalar), 3)
        self.assertTrue(any("yinelenen" in h for h in k.hatalar))

    def test_bicim_hatasi_raporlanir(self) -> None:
        k = katalog.belgelerden([("a.toml", {"bicim": 2, "makine": [{"ad": "m"}]})])
        self.assertTrue(any("desteklenmiyor" in h for h in k.hatalar))

    def test_dizinden_yukle(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "a.toml").write_text('bicim = 1\n[[makine]]\nad = "ana"\n', encoding="utf-8")
            (d / "b.toml").write_text("bozuk = [", encoding="utf-8")
            k = katalog.yukle(d)
            self.assertEqual([m.ad for m in k.makineler], ["ana"])
            self.assertTrue(any("b.toml: okunamadı" in h for h in k.hatalar))
            self.assertEqual(katalog.yukle(d / "yok"), katalog.MakineKatalogu())

    def test_birlestir_yerel_ayarla(self) -> None:
        k = katalog.belgelerden([("a.toml", {"bicim": 1, "makine": [{"ad": "ana"}, {"ad": "uzak"}]})])
        yerel = [Makine(ad="uzak", ssh="h", kok="k")]
        sonuc = katalog.birlestir(k, yerel)
        self.assertIsNone(sonuc[0][1])
        self.assertEqual(sonuc[1][1], yerel[0])


class ProjeKomutTestleri(KasaTesti):
    """EKO-CKR-1b-3: `yh eko proje` komutu, geçici harita üzerinde."""

    def calistir(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "proje", *argv])
        return kod, cikti.getvalue()

    def test_kaydet_ve_listele(self) -> None:
        kod, metin = self.calistir("--json")
        self.assertEqual((kod, json.loads(metin)), (0, {"projeler": [], "hatalar": []}))
        kod, metin = self.calistir("p1", "--tur", "oyun", "--aciklama", "deneme")
        self.assertEqual(kod, 0, metin)
        self.assertIn("proje kaydedildi: p1", metin)
        kod, metin = self.calistir()
        self.assertEqual(kod, 0)
        self.assertIn("- p1 (oyun)", metin)
        veri = json.loads(self.calistir("--json")[1])
        self.assertEqual(veri["hatalar"], [])
        self.assertEqual(
            [(p["ad"], p["tur"], p["aciklama"]) for p in veri["projeler"]], [("p1", "oyun", "deneme")]
        )

    def test_ayni_ad_ve_adsiz_secenek_reddedilir(self) -> None:
        self.assertEqual(self.calistir("p1")[0], 0)
        self.assertNotEqual(self.calistir("p1")[0], 0)
        self.assertNotEqual(self.calistir("--tur", "oyun")[0], 0)

    def test_bozuk_kayit_cikis_1(self) -> None:
        self.assertEqual(self.calistir("p1")[0], 0)
        yol = next(self.kok.rglob("eko/projeler.toml"))
        (yol.parent / "bozuk.toml").write_text("bozuk [[", encoding="utf-8")
        kod, metin = self.calistir("--json")
        self.assertEqual(kod, 1)
        veri = json.loads(metin)
        self.assertEqual([p["ad"] for p in veri["projeler"]], ["p1"])
        self.assertTrue(any("bozuk.toml" in h for h in veri["hatalar"]))
        self.assertEqual(self.calistir()[0], 1)


if __name__ == "__main__":
    unittest.main()


class ProjeKatalogTestleri(unittest.TestCase):
    def test_gecerli_ve_bozuk(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.toml").write_text(
                'bicim = 1\n[[proje]]\nad = "p1"\ntur = "oyun"\n[[proje]]\ntur = "adsiz"\n', encoding="utf-8"
            )
            (Path(d) / "b.toml").write_text("bozuk [[", encoding="utf-8")
            k = katalog.projeler(Path(d))
        self.assertEqual([p.ad for p in k.projeler], ["p1"])
        self.assertTrue(any("b.toml" in h for h in k.hatalar))
        self.assertTrue(any("proje #2" in h for h in k.hatalar))
        self.assertIn("1 proje kaydı", k.metin())

    def test_klasor_yok_bos(self) -> None:
        k = katalog.projeler(Path("yok-klasor-xyz"))
        self.assertEqual((k.projeler, k.hatalar), ((), ()))
        self.assertIn("0 proje", k.metin())


class ProjeEkleTestleri(unittest.TestCase):
    def test_ekler_lf_ve_geri_okur(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            yol = katalog.proje_ekle(Path(d), {"ad": "p1", "tur": "oyun", "etiketler": ["a", "b"]})
            katalog.proje_ekle(Path(d), {"ad": "p2"})
            self.assertNotIn(b"\r", yol.read_bytes())
            k = katalog.projeler(Path(d))
        self.assertEqual(k.hatalar, ())
        self.assertEqual([p.ad for p in k.projeler], ["p1", "p2"])
        self.assertEqual(k.projeler[0].etiketler, ("a", "b"))

    def test_gecersiz_kayit(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(YhHata):
                katalog.proje_ekle(Path(d), {"tur": "adsiz"})
            with self.assertRaises(YhHata):
                katalog.proje_ekle(Path(d), {"ad": "  "})
            self.assertFalse((Path(d) / "projeler.toml").exists())

    def test_ayni_ad_buyuk_kucuk_duyarsiz(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            katalog.proje_ekle(Path(d), {"ad": "Çekirdek"})
            with self.assertRaises(YhHata):
                katalog.proje_ekle(Path(d), {"ad": "çekirdek"})
            with self.assertRaises(YhHata):
                katalog.proje_ekle(Path(d), {"ad": "ÇEKIRDEK"})

    def test_kacis_gidis_donus(self) -> None:
        acik = 'tırnak " ters \\ satır\nikinci\r\tson\x01'
        with tempfile.TemporaryDirectory() as d:
            katalog.proje_ekle(Path(d), {"ad": "k", "aciklama": acik, "etiketler": [acik]})
            k = katalog.projeler(Path(d))
        self.assertEqual(k.hatalar, ())
        self.assertEqual(k.projeler[0].aciklama, acik)
        self.assertEqual(k.projeler[0].etiketler, (acik,))

    def test_crlf_dosyaya_ekleme(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "projeler.toml").write_bytes(b'bicim = 1\r\n[[proje]]\r\nad = "a"\r\n')
            yol = katalog.proje_ekle(Path(d), {"ad": "b"})
            self.assertNotIn(b"\r", yol.read_bytes())
            self.assertEqual(len(katalog.projeler(Path(d)).projeler), 2)
