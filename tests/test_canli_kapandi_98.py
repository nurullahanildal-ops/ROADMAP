"""MOT-BAS-98: sohbette `yh bitti` ile kapanan madde canlı kaydı bayat bırakmaz."""

from __future__ import annotations

import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class CanliKapandiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-CAN", "Canlı", "BE")
        self.bir = islem.ekle(self.ayar, "BE-CAN", "Birinci iş")
        self.iki = islem.ekle(self.ayar, "BE-CAN", "İkinci iş")

    def test_bitti_kayittaki_maddeye_kapandi_koyar(self) -> None:
        m = self.harita().madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Canlı")
        self.assertNotIn("kapandi", kos.canli_oku(self.ayar)["madde"])  # type: ignore[arg-type]
        islem.bitti(self.ayar, self.bir, "test 1/1")
        madde = kos.canli_oku(self.ayar)["madde"]
        self.assertTrue(madde["kapandi"])  # type: ignore[index]
        self.assertEqual(madde["id"], m.id)  # type: ignore[index]  # kayıt silinmez: kaydet baslangic'ı okur

    def test_baska_madde_kapaninca_kayit_degismez(self) -> None:
        m = self.harita().madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Canlı")
        islem.bitti(self.ayar, self.iki, "test 1/1")
        self.assertNotIn("kapandi", kos.canli_oku(self.ayar)["madde"])  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
