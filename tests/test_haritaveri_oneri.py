"""MOT-HRT-1f: kilometre taşı yoksa kategorilerden durak önerisi ve duraklara göre bitiş tahmini."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import haritaveri


class OneriTesti(KasaTesti):
    def test_kilometre_yoksa_oneri(self) -> None:
        h = self.harita()
        if h.kilometre_bilgi():
            self.skipTest("örnek kasada kilometre taşı var")
        b = haritaveri.veri(self.ayar, h)["pano"]["bitis"]
        o = b["kilometre_onerisi"]
        self.assertIsNotNone(o)
        self.assertTrue(1 <= len(o["duraklar"]) <= 3)
        gunler = [d["bitis_gun"] for d in o["duraklar"]]
        self.assertEqual(gunler, sorted(gunler))
        self.assertIn("kilometre taşı olsun mu", o["soru"])

    def test_kilometre_varsa_oneri_yok(self) -> None:
        h = self.harita()
        h.kilometre_bilgi = lambda: {"M1": None}  # type: ignore[method-assign,assignment,return-value]
        self.assertIsNone(haritaveri._oneri(self.ayar, h, 2.0))
