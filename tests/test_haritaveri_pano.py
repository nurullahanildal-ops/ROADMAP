"""MOT-HRT-13a: harita veri dosyası pano alanları (şerit, alt şerit, durum çubuğu)."""

from __future__ import annotations

import unittest
from datetime import date

from tests.ornek import KasaTesti
from yolharitasi import haritaveri


class PanoAlanlariTesti(KasaTesti):
    def test_anahtarlar_ve_bos_durum(self) -> None:
        v = haritaveri.veri(self.ayar, self.harita())
        for a in ("serit", "alt_serit", "durum_cubugu"):
            self.assertIn(a, v)
        self.assertEqual([r["kod"] for r in v["serit"]["renkler"]], ["tamam", "devam", "yarim", "sirada", "soru", "engelli"])
        self.assertEqual(len(v["alt_serit"]["yedi_gun"]), 7)
        self.assertEqual(v["alt_serit"]["son_kararlar"], [])
        self.assertEqual(v["alt_serit"]["limitler"], [])
        self.assertFalse(v["alt_serit"]["gece_raporu"]["var"])
        self.assertFalse(v["serit"]["surucu"]["canli"])

    def test_renk_sayilari_toplama_esit(self) -> None:
        v = haritaveri.veri(self.ayar, self.harita())
        toplam = sum(r["sayi"] for r in v["serit"]["renkler"])
        self.assertEqual(toplam, sum(d["toplam"] for d in v["serit"]["dallar"]))
        self.assertEqual(v["durum_cubugu"]["yuzde"], v["pano"]["bitis"]["yuzde"])
        self.assertTrue(v["durum_cubugu"]["metin"].startswith("%"))

    def test_yedi_gun_bosluklari_sifir(self) -> None:
        g = haritaveri.yedi_gun([{"gun": "2026-11-27", "biten": [1, 2], "acilan": [], "reddedilen": [3]}], date(2026, 11, 28))
        self.assertEqual(g[-1], {"gun": "2026-11-28", "biten": 0, "acilan": 0, "reddedilen": 0})
        self.assertEqual(g[-2], {"gun": "2026-11-27", "biten": 2, "acilan": 0, "reddedilen": 1})
        self.assertEqual(g[0]["gun"], "2026-11-22")

    def test_durum_cubugu_metni(self) -> None:
        p = {"bitis": {"yuzde": 88}, "surucu": {"madde": "ABC-1"}, "kisiden": {"sayi": 2}}
        self.assertEqual(haritaveri.durum_cubugu(p)["metin"], "%88 · ABC-1 · 2 soru")
        p = {"bitis": {"yuzde": 5}, "surucu": {"madde": ""}, "kisiden": {"sayi": 0}}
        self.assertEqual(haritaveri.durum_cubugu(p)["metin"], "%5")


class GeceOzetiTest(unittest.TestCase):
    def test_ham_markdown_sizmaz(self) -> None:
        ham = [
            "Bekleyen soru: 3 · ilk: X", "# Gece raporu", "- Çıkış: DUR",
            "- Biten (2): A-1, A-2", "- A-1: açıklama", "- Kapanmayan: A-3",
        ]
        o = haritaveri._gece_ozeti(ham, "yh/gece", 9)
        self.assertEqual(o, ["Bu gece: 2 bitti · 1 kapanmadı · 3 soru", "Dal: yh/gece · 9 commit"])
        self.assertFalse(any(x.startswith(("#", "- ")) for x in o))

