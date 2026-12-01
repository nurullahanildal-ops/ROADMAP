"""Model ve efor kademeleri ayardan (K-0175): ayar yoksa bugünkü değerler, +1 korunur, geçersiz ayar anlaşılır hata."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import devir, islem, kos
from yolharitasi.ayar import VARSAYILAN_KADEMELER, VARSAYILAN_MODEL_ADI, KademeAyar, kademe_oku, yukle
from yolharitasi.hata import YhHata

OZEL = """
[efor]
kademeler = ["haiku-low", "sonnet-medium", "opus-high", "opus-max"]
varsayilan = "haiku-low"
boyut_l = "opus-max"
haiku-low = ["belge"]
opus-max = ["kritik-karar"]

[efor.modeller]
haiku = "Haiku 5.5"
opus = "Opus Özel"
"""


class VarsayilanTesti(unittest.TestCase):
    def test_bos_ayar_bugunku_degerler(self) -> None:
        k = kademe_oku({})
        self.assertEqual(k, KademeAyar())
        self.assertEqual(k.sira, ("sonnet-low", "sonnet-medium", "opus-high", "opus-xhigh"))
        self.assertEqual(k.adlar, {"sonnet": "Sonnet 5.5", "opus": "Opus 5.5"})
        self.assertEqual((k.varsayilan, k.buyuk), ("sonnet-medium", "opus-high"))
        self.assertEqual(devir.KADEMELER, list(VARSAYILAN_KADEMELER), "eski içe aktarımlar aynı sırayı görür")
        self.assertEqual(devir.MODEL_ADI, VARSAYILAN_MODEL_ADI)

    def test_ust_kademe(self) -> None:
        k = KademeAyar()
        self.assertEqual(k.ust("sonnet-low"), "sonnet-medium")
        self.assertEqual(k.ust("opus-high"), "opus-xhigh")
        self.assertEqual(k.ust("opus-xhigh"), "opus-xhigh", "en üstte kalır")
        self.assertEqual(k.ust("yok-boyle"), "opus-high", "bilinmeyen kademe varsayılandan bir üst")

    def test_yalniz_ad_degisir(self) -> None:
        k = kademe_oku({"modeller": {"opus": "Opus 6"}})
        self.assertEqual(k.sira, VARSAYILAN_KADEMELER)
        self.assertEqual((k.ad("opus"), k.ad("sonnet"), k.ad("haiku")), ("Opus 6", "Sonnet 5.5", "haiku"))

    def test_eksik_varsayilan_ve_taban(self) -> None:
        k = kademe_oku({"kademeler": ["a-low", "b-high"]})
        self.assertEqual((k.varsayilan, k.buyuk), ("a-low", "b-high"), "bugünkü ad sırada yoksa: en ucuz ve 3. (ya da son)")


class GecersizTesti(unittest.TestCase):
    def hata(self, efor: dict[str, object], parca: str) -> None:
        with self.assertRaises(YhHata) as c:
            kademe_oku(efor)
        mesaj = str(c.exception)
        self.assertIn("ayar [efor]", mesaj)
        self.assertIn(parca, mesaj)

    def test_anlasilir_hatalar(self) -> None:
        self.hata({"kademeler": "opus-high"}, "yazı listesi")
        self.hata({"kademeler": []}, "yazı listesi")
        self.hata({"kademeler": ["Opus High"]}, "`Opus High` geçersiz; biçim `model-efor`")
        self.hata({"kademeler": ["opus"]}, "`opus` geçersiz")
        self.hata({"kademeler": ["opus-high", "opus-high"]}, "iki kez yazılmış (opus-high)")
        self.hata({"varsayilan": "opus-max"}, "varsayilan = 'opus-max' kademeler içinde yok; seçenekler: sonnet-low")
        self.hata({"boyut_l": 3}, "boyut_l = 3 kademeler içinde yok")
        self.hata({"modeller": {"opus": 5}}, "modeller tablo olmalı")
        self.hata({"modeller": ["opus"]}, "modeller tablo olmalı")
        self.hata({"kategori": {"GUV": "opus-max"}}, "kategori GUV = 'opus-max' kademeler içinde yok")
        self.hata({"kategori": "GUV"}, "kategori tablo olmalı")
        self.hata({"opus-max": ["kritik"]}, "`opus-max` tanınmıyor")
        self.hata({"opus-high": "mimari"}, "opus-high anahtar sözcük listesi olmalı")

    def test_gecerli_sablonlar(self) -> None:
        for ad in ("yazilim", "donanim-3b"):
            from yolharitasi.ayar import sablon_oku

            self.assertEqual(kademe_oku(sablon_oku(ad).get("efor", {})).sira, VARSAYILAN_KADEMELER, ad)


class AyarIleTesti(KasaTesti):
    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def test_ayarsiz_proje_bugunku_kademeler(self) -> None:
        self.assertEqual(self.ayar.kademe, KademeAyar())
        k = devir.kart(self.ayar)
        self.assertIn("Sonnet 5.5 · medium", k)

    def test_ozel_kademe_ve_ad(self) -> None:
        self.ayar_ekle(OZEL)
        a = self.ayar
        self.assertEqual(a.kademe.sira, ("haiku-low", "sonnet-medium", "opus-high", "opus-max"))
        h = self.harita()
        e = devir.efor_sec(a, h, h.madde("be-ses-2"))
        self.assertEqual((e.kademe, e.neden), ("haiku-low", "varsayılan"))
        self.assertIn("Haiku 5.5 · low", devir.kart(a))
        self.assertEqual(devir.efor_tablo(a, "kritik karar ver").kademe, "opus-max")
        islem.ekle(a, "BE-SES", "Büyük iş", alanlar={"boyut": "L"})
        h = self.harita()
        e = devir.efor_sec(a, h, h.madde("be-ses-6"))
        self.assertEqual(e.kademe, "opus-max", "boyut L tabanı ayardan")
        self.assertIn("boyut L", e.neden)

    def test_tekrarda_arti_bir_korunur(self) -> None:
        self.ayar_ekle(OZEL)
        islem.sorun(self.ayar, "be-ses-2", "olmadı", "dis")
        h = self.harita()
        e = devir.efor_sec(self.ayar, h, h.madde("be-ses-2"))
        self.assertEqual(e.kademe, "sonnet-medium", "haiku-low + 1")
        self.assertIn("+1: önceki deneme sorunla bitti", e.neden)

    def test_tekrarda_arti_bir_varsayilan(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "olmadı", "dis")
        h = self.harita()
        e = devir.efor_sec(self.ayar, h, h.madde("be-ses-2"))
        self.assertEqual(e.kademe, "opus-high", "sonnet-medium + 1, bugünkü davranış")

    def test_kos_tekrar_kademesi_ayardan(self) -> None:
        self.ayar_ekle(OZEL)
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(kos._tekrar_kademe(self.ayar, h, m), ("sonnet", "medium", "yeni ajan"))
        self.assertEqual(kos._bu_kademe(self.ayar, h, m, 1), "sonnet-medium")

    def test_efor_dogrulama_ozel_kademeden(self) -> None:
        self.ayar_ekle(OZEL)
        islem.alanlari_denetle(self.ayar, {"efor": "opus-max"})
        islem.ekle(self.ayar, "BE-SES", "Özel efor", alanlar={"efor": "haiku-low"})
        with self.assertRaises(YhHata) as c:
            islem.alanlari_denetle(self.ayar, {"efor": "opus-xhigh"})
        self.assertIn("haiku-low | sonnet-medium | opus-high | opus-max", str(c.exception))
        islem.alanlari_denetle(self.ayar, {"boyut": "S"})

    def test_alan_eforu_ozel_sirada(self) -> None:
        self.ayar_ekle(OZEL)
        h = self.harita()
        e = devir.efor_sec(self.ayar, h, h.madde("ui-ajn-1b"))
        self.assertEqual(e.kademe, "sonnet-medium", "alan eforu sonnet-medium yeni sırada da var")
        self.ayar_ekle('\n[efor.kategori]\nUI = "opus-max"\n')
        h = self.harita()
        self.assertEqual(devir.efor_sec(self.ayar, h, h.madde("ui-ajn-1b")).neden, "alan efor")

    def test_gecersiz_proje_ayari_yuklenmez(self) -> None:
        self.ayar_ekle('\n[efor]\nkademeler = ["sonnet-medium", "Opus"]\n')
        with self.assertRaises(YhHata) as c:
            yukle(self.kok)
        self.assertIn("ayar [efor] kademeler: `Opus` geçersiz", str(c.exception))


if __name__ == "__main__":
    unittest.main()
