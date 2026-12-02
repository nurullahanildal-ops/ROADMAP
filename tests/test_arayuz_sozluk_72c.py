"""MOT-BAS-72c: Türkçe metin izleri sözlüğü, İngilizce sözlük ayrı dosyada."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import arayuz_iz as ai
from yolharitasi import arayuz_iz_en as en

KOK = Path(__file__).resolve().parents[1]


def _kodlar(satir: str) -> set[str]:
    return {iz.kod for iz in ai.eslesen(satir)}


class SozlukYapiTest(unittest.TestCase):
    def test_ingilizce_ayri_dosya(self) -> None:
        self.assertTrue((KOK / "motor" / "yolharitasi" / "arayuz_iz_en.py").is_file())
        for liste in (en.ABARTI, en.YER_TUTUCU, en.SELAMLAMA, en.SAYI_BIRIM, en.SAYI_OLCUT):
            self.assertTrue(liste)
            self.assertTrue(all(s == s.lower() and s.strip() == s for s in liste))

    def test_turkce_sozluk_dolu(self) -> None:
        for anahtar in ("abarti-kelime", "yer-tutucu", "selamlama-baslik", "sayi-birim", "sayi-olcut"):
            with self.subTest(anahtar=anahtar):
                self.assertTrue(ai.SOZLUK_TR[anahtar])
        self.assertGreaterEqual(len(ai.SOZLUK_TR["abarti-kelime"]), 15)

    def test_ingilizce_izler_metin_turu_ve_tabloda(self) -> None:
        self.assertEqual({iz.kod for iz in ai.METIN_EN},
                         {"abarti-kelime-en", "yer-tutucu-en", "selamlama-baslik-en", "sayi-iddiasi-en"})
        self.assertTrue(all(iz.tur == "metin" for iz in ai.METIN_EN))
        self.assertTrue(set(ai.METIN_EN) <= set(ai.TUM))
        self.assertEqual(ai.dogrula(), [])

    def test_turkce_listede_ingilizce_sozcuk_yok(self) -> None:
        for s in en.ABARTI:
            with self.subTest(sozcuk=s):
                self.assertNotIn("abarti-kelime", _kodlar(s))


class TurkceTest(unittest.TestCase):
    def test_yakalar(self) -> None:
        ornek = {
            "Harikadır bu ürün": "abarti-kelime",
            "İNANILMAZ hız": "abarti-kelime",
            "Yeni nesil arayüz": "abarti-kelime",
            "Mükemmel bir deneyim": "abarti-kelime",
            "çığır  açan yöntem": "abarti-kelime",
            "# Hoşgeldiniz": "selamlama-baslik",
            "<h2>Selamlar</h2>": "selamlama-baslik",
            "başlık buraya": "yer-tutucu",
            "Açıklama buraya gelecek": "yer-tutucu",
            "Deneme metni": "yer-tutucu",
            "5M+ indirme": "sayi-iddiasi",
            "%40 daha verimli": "sayi-iddiasi",
            "3x daha hızlı": "sayi-iddiasi",
        }
        for satir, kod in ornek.items():
            with self.subTest(satir=satir):
                self.assertIn(kod, _kodlar(satir))

    def test_temiz(self) -> None:
        for satir in ["Son 30 günde 12 sipariş", "<h1>Siparişler</h1>", "Merhaba diyen e-posta", "barınak listesi",
                      "Fatura kesildi", "12 kullanıcı çevrimiçi"]:
            with self.subTest(satir=satir):
                self.assertEqual(_kodlar(satir), set())


class IngilizceTest(unittest.TestCase):
    def test_yakalar(self) -> None:
        ornek = {
            "A revolutionary way to plan": "abarti-kelime-en",
            "Game changing app": "abarti-kelime-en",
            "game-changer for teams": "abarti-kelime-en",
            "Seamlessly sync your files": "abarti-kelime-en",
            "Blazing  fast search": "abarti-kelime-en",
            "John Doe": "yer-tutucu-en",
            "Your text here": "yer-tutucu-en",
            "<h1>Welcome back</h1>": "selamlama-baslik-en",
            "## Hello": "selamlama-baslik-en",
            "10K+ users trust us": "sayi-iddiasi-en",
            "99% uptime": "sayi-iddiasi-en",
            "3x faster builds": "sayi-iddiasi-en",
        }
        for satir, kod in ornek.items():
            with self.subTest(satir=satir):
                self.assertIn(kod, _kodlar(satir))

    def test_temiz(self) -> None:
        for satir in ["<h1>Orders</h1>", "The welcome email was sent", "12 users online", "<h1>Hellofoo</h1>",
                      '<i class="font-awesome"></i>', "Sign in with a magic link"]:
            with self.subTest(satir=satir):
                self.assertEqual(_kodlar(satir), set())

    def test_dilden_bagimsiz_iz_tek_kez(self) -> None:
        # Lorem ipsum ve ünlem yalnız Türkçe listede: İngilizce satırda bir kez sayılır.
        self.assertEqual(_kodlar("Lorem ipsum dolor"), {"yer-tutucu"})
        self.assertEqual(_kodlar("Saved!"), {"unlem"})


class TaramaTest(unittest.TestCase):
    def test_ingilizce_dosya_taranir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            kok = Path(d)
            (kok / "index.html").write_text(
                "<h1>Welcome</h1>\n<p>Revolutionary tools for 10K+ customers</p>\n<p>Fatura listesi</p>\n",
                encoding="utf-8")
            bulgular = ai.tara(kok)
            kodlar = {(b.satir, b.iz.kod) for b in bulgular}
            self.assertIn((1, "selamlama-baslik-en"), kodlar)
            self.assertIn((2, "abarti-kelime-en"), kodlar)
            self.assertIn((2, "sayi-iddiasi-en"), kodlar)
            self.assertNotIn(3, {b.satir for b in bulgular})
            self.assertEqual(ai.derece(bulgular), "agir")


if __name__ == "__main__":
    unittest.main()
