"""MOT-BAS-72a: yapay görünümlü arayüz iz listesi verisi ve CC BY 4.0 atıfı."""

from __future__ import annotations

import unittest
from pathlib import Path

from yolharitasi import arayuz_iz as ai

KOK = Path(__file__).resolve().parents[1]


def _kodlar(satir: str) -> set[str]:
    return {iz.kod for iz in ai.eslesen(satir)}


class TabloTest(unittest.TestCase):
    def test_tablo_tutarli(self) -> None:
        self.assertEqual(ai.dogrula(), [])

    def test_tur_ayrimi(self) -> None:
        self.assertTrue(ai.tur_izleri("gorsel"))
        self.assertTrue(ai.tur_izleri("metin"))
        self.assertEqual(len(ai.tur_izleri("gorsel")) + len(ai.tur_izleri("metin")), len(ai.TUM))
        with self.assertRaises(ValueError):
            ai.tur_izleri("ses")

    def test_kabuldeki_gorsel_izler_var(self) -> None:
        beklenen = {"mor-mavi-degrade", "degrade-yazi", "renkli-parlama", "emoji-ikon", "kalin-baslik",
                    "rastgele-bosluk", "transition-all", "kart-buyume"}
        self.assertEqual({iz.kod for iz in ai.GORSEL}, beklenen)

    def test_kabuldeki_metin_izleri_var(self) -> None:
        beklenen = {"abarti-kelime", "unlem", "etiket-nokta", "yer-tutucu", "selamlama-baslik", "sayi-iddiasi"}
        self.assertEqual({iz.kod for iz in ai.METIN}, beklenen)

    def test_dogrula_bozuk_tabloyu_yakalar(self) -> None:
        bozuk = (ai.Iz("x", "ses", "orta", "(", "", "o"), ai.Iz("x", "metin", "agir", "a", "a", "a"))
        hatalar = ai.dogrula(bozuk)
        self.assertTrue(any("tekrar" in h for h in hatalar))
        self.assertTrue(any("tür" in h for h in hatalar))
        self.assertTrue(any("ağırlık" in h for h in hatalar))
        self.assertTrue(any("derlenmiyor" in h for h in hatalar))
        self.assertTrue(any("boş" in h for h in hatalar))


class GorselDesenTest(unittest.TestCase):
    def test_yakalar(self) -> None:
        ornek = {
            "background: linear-gradient(135deg, #8b5cf6, #3b82f6);": "mor-mavi-degrade",
            '<div className="bg-gradient-to-r from-purple-500 to-blue-500">': "mor-mavi-degrade",
            "-webkit-background-clip: text;": "degrade-yazi",
            "box-shadow: 0 0 40px rgba(139, 92, 246, 0.5);": "renkli-parlama",
            '<span className="shadow-purple-500/50">': "renkli-parlama",
            "<h3>🚀 Hızlı</h3>": "emoji-ikon",
            "font-weight: 900;": "kalin-baslik",
            '<h1 className="font-extrabold">': "kalin-baslik",
            "padding: 13px;": "rastgele-bosluk",
            "margin-top: 22px;": "rastgele-bosluk",
            "gap: 10px;": "rastgele-bosluk",
            "transition: all 0.3s ease;": "transition-all",
            ".card:hover { transform: scale(1.05); }": "kart-buyume",
            '<div className="hover:-translate-y-1">': "kart-buyume",
        }
        for satir, kod in ornek.items():
            with self.subTest(satir=satir):
                self.assertIn(kod, _kodlar(satir))

    def test_temiz_satir(self) -> None:
        temiz = [
            "background: #ffffff;",
            "background: linear-gradient(#f5f5f5, #eeeeee);",
            "box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);",
            "font-weight: 600;",
            "padding: 16px;",
            "margin: 8px;",
            "gap: 24px;",
            "transition: color 0.2s;",
            "color: red !important;",
            "if (a !== b) { return; }",
        ]
        for satir in temiz:
            with self.subTest(satir=satir):
                self.assertEqual(_kodlar(satir), set())


class MetinDesenTest(unittest.TestCase):
    def test_yakalar(self) -> None:
        ornek = {
            "Devrimci bir deneyim sizi bekliyor": "abarti-kelime",
            "<p>Kaydınız tamam!</p>": "unlem",
            "<button>Kaydet.</button>": "etiket-nokta",
            "Lorem ipsum dolor sit amet": "yer-tutucu",
            "<h1>Hoş geldiniz</h1>": "selamlama-baslik",
            "# Merhaba dünya": "selamlama-baslik",
            "10K+ kullanıcı güveniyor": "sayi-iddiasi",
            "%99 memnuniyet": "sayi-iddiasi",
        }
        for satir, kod in ornek.items():
            with self.subTest(satir=satir):
                self.assertIn(kod, _kodlar(satir))

    def test_temiz_satir(self) -> None:
        for satir in ["<button>Kaydet</button>", "<h1>Siparişler</h1>", "Son 30 günde 12 sipariş"]:
            with self.subTest(satir=satir):
                self.assertEqual(_kodlar(satir), set())


class AtifTest(unittest.TestCase):
    def test_atif_satiri(self) -> None:
        self.assertIn("heydamir/unslop, CC BY 4.0", ai.ATIF)
        kaynak = (KOK / "motor" / "yolharitasi" / "arayuz_iz.py").read_text(encoding="utf-8")
        self.assertIn("heydamir/unslop", kaynak)

    def test_readme_atif(self) -> None:
        for ad in ("README.md", "README.en.md"):
            with self.subTest(dosya=ad):
                metin = (KOK / ad).read_text(encoding="utf-8")
                self.assertIn("heydamir/unslop, CC BY 4.0", metin)


if __name__ == "__main__":
    unittest.main()
