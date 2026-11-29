from __future__ import annotations

import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import ara, duraklat, islem, kos, olay


class DuraklatTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-DUR", "Dur", "BE")
        self.bir = islem.ekle(self.ayar, "BE-DUR", "Birinci iş")
        self.iki = islem.ekle(self.ayar, "BE-DUR", "İkinci iş")

    def madde(self, kimlik: str):  # type: ignore[no-untyped-def]
        return self.harita().madde(kimlik)

    def olaylar(self, ad: str) -> list[dict[str, object]]:
        return [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == ad]

    def test_isaret_yazilir_ve_olay(self) -> None:
        m = self.madde(self.bir)
        self.assertFalse(duraklat.duraklatildi_mi(self.ayar, m.id))
        duraklat.duraklat(self.ayar, m.kod)
        self.assertTrue(duraklat.duraklatildi_mi(self.ayar, m.id))
        self.assertTrue(duraklat.duraklatildi_mi(self.ayar))
        self.assertEqual(len(self.olaylar("duraklat")), 1)
        duraklat.duraklat(self.ayar, m.kod)  # ikinci kez: yeni olay yok
        self.assertEqual(len(self.olaylar("duraklat")), 1)

    def test_canli_kayitta_duraklatildi(self) -> None:
        m = self.madde(self.bir)
        kos.canli_madde(self.ayar, m, "sonnet", "medium", "BE › Dur")
        self.assertIn("canlı", duraklat.duraklat(self.ayar))  # KOD yok: canlı madde
        self.assertTrue(kos.canli_oku(self.ayar)["madde"]["duraklatildi"])  # type: ignore[index]
        duraklat.devam(self.ayar)
        self.assertNotIn("duraklatildi", kos.canli_oku(self.ayar)["madde"])  # type: ignore[arg-type]
        self.assertFalse(duraklat.duraklatildi_mi(self.ayar))

    def test_devam_ara_kayit_ve_olay(self) -> None:
        m = self.madde(self.bir)
        ara.yaz(self.ayar, m.kod, "yarım kaldı", "sürdür")
        duraklat.duraklat(self.ayar, m.kod)
        metin = duraklat.devam(self.ayar, m.kod)
        self.assertIn("ara kayıt 1 satır", metin)
        self.assertIn(f"/yh {m.kod}", metin)
        self.assertEqual(self.olaylar("devam")[0]["ara_satir"], 1)
        self.assertTrue(ara.ara_yolu(self.ayar, m.id).exists())  # kayıt kalır

    def test_hatalar(self) -> None:
        with self.assertRaises(ValueError):
            duraklat.duraklat(self.ayar)  # canlı madde yok
        with self.assertRaises(ValueError):
            duraklat.devam(self.ayar)  # duraklatılmış yok
        a, b = self.madde(self.bir), self.madde(self.iki)
        duraklat.duraklat(self.ayar, a.kod)
        duraklat.duraklat(self.ayar, b.kod)
        with self.assertRaises(ValueError):
            duraklat.devam(self.ayar)  # belirsiz: KOD gerek
        duraklat.devam(self.ayar, a.kod)
        self.assertTrue(duraklat.duraklatildi_mi(self.ayar, b.id))


if __name__ == "__main__":
    unittest.main()
