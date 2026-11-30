"""Kayıtlı devir kartı canlı durumla çelişince okuyan yüzey bunu görür (MOT-VRM-5c, R-18)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import devir, islem


class DevirTazelikTesti(KasaTesti):
    def _devir_md(self) -> str:
        return (self.ayar.durum_dizini / "devir.md").read_text(encoding="utf-8")

    def test_kart_yoksa_none(self) -> None:
        (self.ayar.durum_dizini / "devir.md").unlink(missing_ok=True)
        self.assertIsNone(devir.tazelik(self.ayar))
        self.assertEqual(devir.kayitli_kart(self.ayar), "")

    def test_yeni_kart_taze(self) -> None:
        devir.kart(self.ayar)
        tz = devir.tazelik(self.ayar)
        assert tz is not None
        self.assertFalse(tz.bayat, tz.nedenler)
        self.assertEqual(tz.kayitli_oran, tz.canli_oran)
        self.assertEqual(tz.kayitli_siradaki, "BE-SES-2")
        self.assertEqual(tz.satir(), "")
        self.assertNotIn("Bayat", devir.kayitli_kart(self.ayar))

    def test_is_bitince_bayat_ve_canli_gosterilir(self) -> None:
        devir.kart(self.ayar)
        once = self._devir_md()
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 12/12")
        tz = devir.tazelik(self.ayar)
        assert tz is not None
        self.assertTrue(tz.bayat)
        self.assertNotEqual(tz.kayitli_oran, tz.canli_oran)
        self.assertEqual(tz.kayitli_siradaki, "BE-SES-2")
        self.assertNotEqual(tz.canli_siradaki, "BE-SES-2")
        okunan = devir.kayitli_kart(self.ayar).splitlines()
        self.assertEqual(okunan[-1], devir.CIZGI)
        self.assertTrue(okunan[-2].startswith("Bayat   kayıtlı kart eski: "), okunan[-2])
        self.assertIn(f"→ {tz.canli_oran}", okunan[-2])
        self.assertIn(f"sıradaki BE-SES-2 → {tz.canli_siradaki or 'yok'}", okunan[-2])
        self.assertEqual(self._devir_md(), once)  # bilgi sahipliği: okuma dosyayı değiştirmez

    def test_yalniz_oran_farki_da_bayat(self) -> None:
        devir.kart(self.ayar)
        yol = self.ayar.durum_dizini / "devir.md"
        tz0 = devir.tazelik(self.ayar)
        assert tz0 is not None and tz0.kayitli_oran
        yol.write_text(self._devir_md().replace(tz0.kayitli_oran, "%1 (1 / 99)"), encoding="utf-8")
        tz = devir.tazelik(self.ayar)
        assert tz is not None
        self.assertTrue(tz.bayat)
        self.assertEqual(tz.nedenler, [f"oran %1 (1 / 99) → {tz.canli_oran}"])

    def test_sade_kipte_siradaki_parantezden_okunur(self) -> None:
        kart_ = [
            "Sırada  Düz cümle MOT-X-1 geçer",
            "        (BE-SES-2 Node yolunu kapat · yol)",
            "        neden: x",
            "Sohbet  aynı",
        ]
        from yolharitasi.harita import Harita

        self.assertEqual(devir._kayitli_siradaki(Harita.yukle(self.ayar), kart_), "BE-SES-2")

    def test_yeniden_uretilince_taze(self) -> None:
        devir.kart(self.ayar)
        islem.basla(self.ayar, "be-ses-2")
        islem.bitti(self.ayar, "be-ses-2", "test 12/12")
        tz = devir.tazelik(self.ayar)
        assert tz is not None and tz.bayat
        devir.kart(self.ayar)
        tz2 = devir.tazelik(self.ayar)
        assert tz2 is not None
        self.assertFalse(tz2.bayat, tz2.nedenler)


if __name__ == "__main__":
    unittest.main()
