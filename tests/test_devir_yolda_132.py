from __future__ import annotations

import shutil
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import devir, islem, olay, suzgec


class DevirYoldaTesti(KasaTesti):
    def satirlar(self, kayit: list[tuple[str, dict[str, object]]]) -> list[str]:
        olay.yaz(self.ayar.durum_dizini, "kos_sur_basla")
        for ad, alanlar in kayit:
            olay.yaz(self.ayar.durum_dizini, ad, **alanlar)
        with mock.patch("yolharitasi.git.commitlenmemis", return_value=[]):
            kart = devir.kart(self.ayar, yaz=False)
        return [s for s in kart.splitlines() if s.startswith("Yolda")]

    def test_en_cok_uc_satir_ve_kalan_sayisi(self) -> None:
        s = self.satirlar([("sorun", {"sorun": f"S-{i}", "neden": f"engel {i}"}) for i in range(8)])
        self.assertEqual(len(s), 3)
        self.assertTrue(s[-1].endswith("(+5)"), s[-1])

    def test_uc_satirda_sayac_yok(self) -> None:
        s = self.satirlar([("sorun", {"sorun": f"S-{i}", "neden": f"engel {i}"}) for i in range(3)])
        self.assertEqual(len(s), 3)
        self.assertNotIn("(+", "".join(s))

    def test_ayni_baslik_bir_kez(self) -> None:
        s = self.satirlar([("sorun", {"sorun": f"S-{i}", "neden": "aynı engel"}) for i in range(5)])
        self.assertEqual(len(s), 1)
        self.assertNotIn("(+", s[0])

    def test_kapali_sorun_yazilmaz(self) -> None:
        s = self.satirlar(
            [
                ("sorun", {"sorun": "S-1", "neden": "kapanan engel"}),
                ("sorun", {"sorun": "S-2", "neden": "açık engel"}),
                ("sorun_kapandi", {"sorun": "S-1"}),
            ]
        )
        self.assertEqual(len(s), 1)
        self.assertIn("açık engel", s[0])


class DevirYoldaSoruTesti(KasaTesti):
    """MOT-KOS-110: koşuda sorulan soru cevaplanınca ya da madde kapanınca kartın `Yolda` satırından düşer."""

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"sade": "Birinci iş düzgün"})
        olay.yaz(self.ayar.durum_dizini, "kos_sur_basla")
        olay.yaz(self.ayar.durum_dizini, "kos_kaydet", id=self.bir, sonuc="soru")

    def yolda(self) -> list[str]:
        with mock.patch("yolharitasi.git.commitlenmemis", return_value=[]):
            kart = devir.kart(self.ayar, yaz=False)
        return [s for s in kart.splitlines() if s.startswith("Yolda")]

    def test_bekleyen_soru_gorunur(self) -> None:
        islem._kutu(self.ayar, self.bir, "?")
        s = self.yolda()
        self.assertEqual(len(s), 1)
        self.assertIn("kişiden cevap bekleniyor", s[0])

    def test_cevaplanan_soru_dusar(self) -> None:
        islem._kutu(self.ayar, self.bir, "?")
        suzgec.cevap(self.ayar, self.bir, "evet")
        self.assertEqual(self.yolda(), [])

    def test_kapanan_madde_sorusu_dusar(self) -> None:
        islem._kutu(self.ayar, self.bir, "x")
        self.assertEqual(self.yolda(), [])
