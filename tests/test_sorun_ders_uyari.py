from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem


class SorunDersUyariTesti(KasaTesti):
    def test_dersiz_kapanista_uyari_engellemez(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "şarj bitti", "dis", bekle="şarj")
        kimlik, uyarilar = islem.kapat_uyarili(self.ayar, "S-0001", "şarj oldu")
        self.assertEqual(kimlik, "S-0001")
        self.assertEqual(len(uyarilar), 1)
        self.assertIn("ders yazılmadan", uyarilar[0])
        self.assertEqual(self.harita().sorunlar["S-0001"].durum, "kapali")

    def test_ayni_tur_ikinci_kez_ders_onerir(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "şarj bitti", "dis", bekle="şarj")
        islem.kapat_uyarili(self.ayar, "S-0001")
        islem.sorun(self.ayar, "be-ses-2", "kablo koptu", "dis", bekle="kablo")
        _, uyarilar = islem.kapat_uyarili(self.ayar, "S-0002")
        self.assertEqual(len(uyarilar), 2)
        self.assertIn("2. kez", uyarilar[1])
        self.assertIn("S-0001", uyarilar[1])

    def test_dersli_kapanista_uyari_yok(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "şarj bitti", "dis", bekle="şarj")
        ders = self.kok / "ders.md"
        ders.write_text("# ders\n", encoding="utf-8")
        _, uyarilar = islem.kapat_uyarili(self.ayar, "S-0001", ders=str(ders))
        self.assertEqual(uyarilar, [])

    def test_cozum_bitince_uyari_sonuca_girer(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        islem.sorun(self.ayar, "be-ses-2", "WebSocket kopuyor", "engel", cozum="yeni")
        r = islem.bitti(self.ayar, "be-ses-6", "test 3/3")
        self.assertEqual(r["kapanan_sorun"], ["S-0001"])
        self.assertTrue(any("ders yazılmadan" in u for u in r["uyari"]))


if __name__ == "__main__":
    unittest.main()
