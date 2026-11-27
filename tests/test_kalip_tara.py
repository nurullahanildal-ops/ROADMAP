from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import haritaveri, kalip, olay


class GecmisTaraTesti(KasaTesti):
    def hafiza_ac(self) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n', encoding="utf-8")

    def eski_ret(self, kimlik: str, neden: str) -> None:
        # isle çağrılmadan yazılır: işlemden önceki eski günlüğü taklit eder
        olay.yaz(self.ayar.durum_dizini, "bitti_reddi", id=kimlik, neden=neden)

    def test_kuru_kosu_yazmaz(self) -> None:
        self.hafiza_ac()
        for i in range(4):
            self.eski_ret(f"be-ses-{i}", f"kanıt dosyası yok {i}")
        self.eski_ret("be-ses-1", "başka neden")
        onceki = olay.oku(self.ayar.durum_dizini)
        b = kalip.gecmis_tara(self.ayar)
        self.assertEqual([(x["kalip"], x["sayi"], x["ders"]) for x in b], [("ret|kanıt dosyası yok", 4, None)])
        self.assertEqual(olay.oku(self.ayar.durum_dizini), onceki)
        self.assertEqual(kalip.bekleyenler(self.ayar), [])

    def test_yaz_bir_kez_acar(self) -> None:
        self.hafiza_ac()
        for i in range(3):
            self.eski_ret("be-ses-2", f"kanıt dosyası yok {i}")
        b = kalip.gecmis_tara(self.ayar, yaz=True)
        self.assertEqual(len(b), 1)
        self.assertIsNotNone(b[0]["ders"])
        self.assertEqual(len(kalip.bekleyenler(self.ayar)), 1)
        self.assertEqual(kalip.gecmis_tara(self.ayar, yaz=True), [], "ikinci taramada yeni taslak yok")
        self.assertEqual(len(kalip.bekleyenler(self.ayar)), 1)

    def test_esik_alti_taranmaz(self) -> None:
        self.hafiza_ac()
        self.eski_ret("be-ses-2", "x 1")
        self.eski_ret("be-ses-4", "x 2")
        self.assertEqual(kalip.gecmis_tara(self.ayar), [])


class TekrarlarTesti(unittest.TestCase):
    def test_harita_verisi_sayisiyla(self) -> None:
        k = [
            {"zaman": "2026-11-20T10:00:00", "olay": "bitti_reddi", "id": "a-1", "neden": "kanıt yok 1"},
            {"zaman": "2026-11-21T10:00:00", "olay": "bitti_reddi", "id": "a-2", "neden": "kanıt yok 2"},
            {"zaman": "2026-11-22T10:00:00", "olay": "bitti_reddi", "id": "a-3", "neden": "tek seferlik"},
            {"zaman": "2026-11-22T11:00:00", "olay": "kalip_taslak", "kalip": "ret|kanıt yok", "ders": "d-1"},
        ]
        t = kalip.tekrarlar(k)
        self.assertEqual(len(t), 1)
        self.assertEqual((t[0]["tur"], t[0]["kalip"], t[0]["sayi"], t[0]["ders"]), ("ret", "kanıt yok", 2, "d-1"))
        self.assertEqual(kalip.tekrarlar(k, en_az=1)[1]["kalip"], "tek seferlik")


class HaritaVeriTesti(KasaTesti):
    def test_sorunlar_tekrarlar_alani(self) -> None:
        for i in range(2):
            olay.yaz(self.ayar.durum_dizini, "bitti_reddi", id="be-ses-2", neden=f"kanıt yok {i}")
        s = haritaveri.veri(self.ayar, self.harita())["sorunlar"]
        self.assertEqual(s["tekrarlar"][0]["sayi"], 2)


if __name__ == "__main__":
    unittest.main()
