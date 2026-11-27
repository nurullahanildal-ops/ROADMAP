from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos
from yolharitasi.hata import YhHata


class KosKipiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.iki = islem.ekle(self.ayar, "BE-KOS", "İkinci iş", bagimli=[self.bir])
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def bitiren(self, cagrilar: list[str], isteyen: str = "") -> Any:
        def sahte(ayar, istem, model, efor):  # type: ignore[no-untyped-def]
            cagrilar.append(istem)
            kimlik = self.bir if f"PAKET {self.kod(self.bir)}" in istem else self.iki
            islem.bitti(ayar, kimlik, "test 1/1")
            if isteyen and len(cagrilar) == 1:
                kos.dur_iste(ayar)
            return 0, "durum: bitti"

        return sahte

    def test_kos_kipi_dur_isteginde_eldeki_maddeden_sonra_durur(self) -> None:
        cagrilar: list[str] = []
        son = kos.sur(self.ayar, calistir=self.bitiren(cagrilar, "dur"), kip="kos")
        self.assertEqual(len(cagrilar), 1)
        self.assertIn("dur isteği", son)
        self.assertEqual(self.harita().madde(self.bir).kutu, "x")
        self.assertEqual(self.harita().madde(self.iki).kutu, " ")
        self.assertFalse(kos.dur_isareti(self.ayar).exists(), "işaret koşu sonunda silinir")

    def test_dur_iste_isaret_yazar(self) -> None:
        self.assertFalse(kos.dur_isareti(self.ayar).exists())
        self.assertIn("dur isteği yazıldı", kos.dur_iste(self.ayar))
        self.assertTrue(kos.dur_isareti(self.ayar).exists())

    def test_gece_kipi_dur_isteğini_yok_sayar(self) -> None:
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar, "dur"), kip="gece")
        self.assertEqual(len(cagrilar), 2)
        self.assertEqual(self.harita().madde(self.iki).kutu, "x")

    def test_eski_dur_istegi_yeni_kos_kosusunu_durdurmaz(self) -> None:
        kos.dur_isareti(self.ayar).write_text("dur", encoding="utf-8")
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar), kip="kos")
        self.assertEqual(len(cagrilar), 2)

    def test_kos_kipi_limitte_bekleme_durur(self) -> None:
        bekleme: list[float] = []
        son = kos.sur(self.ayar, calistir=lambda *a: (1, "Claude usage limit reached"), kip="kos", uyku=bekleme.append)
        self.assertIn("DUR limit", son)
        self.assertEqual(bekleme, [])
        self.assertEqual(self.harita().madde(self.bir).kutu, "/")

    def test_kos_kipi_gece_dali_acmaz_rapor_yazar(self) -> None:
        cagrilar: list[str] = []
        kos.sur(self.ayar, calistir=self.bitiren(cagrilar), kip="kos")
        self.assertTrue(kos.rapor_yolu(self.ayar).exists())

    def test_bilinmeyen_kip_hata(self) -> None:
        with self.assertRaises(YhHata):
            kos.sur(self.ayar, calistir=lambda *a: (0, ""), kip="x")

    def test_devret_kipi_komuta_gecirir(self) -> None:
        komutlar: list[list[str]] = []
        kos.devret(self.ayar, baslat=lambda k, g: komutlar.append(k) or 7, kip="kos")
        self.assertEqual(komutlar[0][komutlar[0].index("--kip") + 1], "kos")


if __name__ == "__main__":
    unittest.main()
