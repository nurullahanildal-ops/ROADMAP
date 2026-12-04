from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import devir, olay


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
