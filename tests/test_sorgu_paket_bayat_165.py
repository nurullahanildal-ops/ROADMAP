"""Cevaplanmış ve işi bitmiş bulgu sorgu paketine yeniden girmez (MOT-BAS-165, K-0399)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import sorgu, sorgu_paket, sorgu_uygula

KANIT = "yol-haritasi/alanlar/Backend-Çekirdek/Ses yolu.md:1"


class BayatBulguTesti(KasaTesti):
    def _paket(self, **alan: str) -> str:
        bulgu = {"onem": "KRİTİK", "ozet": "tek komutla akış yok", "kanit": KANIT, **alan}
        return sorgu_paket.paket(self.ayar, self.harita(), [bulgu])

    def test_cevapsiz_bulgu_pakette(self) -> None:
        self.assertIn("tek komutla akış yok", self._paket())

    def test_cevaplanmis_maddesiz_bulgu_dusar(self) -> None:
        for durum in ("karar", "atlandi"):
            self.assertNotIn("tek komutla akış yok", self._paket(durum=durum))

    def test_duzeltmesi_acik_bulgu_pakette(self) -> None:
        self.assertIn("tek komutla akış yok", self._paket(durum="karar", madde="be-ses-2"))

    def test_duzeltmesi_biten_bulgu_dusar(self) -> None:
        h = self.harita()
        biten = next(m.id for m in h.maddeler.values() if h.etkin(m) in sorgu_paket.BITMIS)
        self.assertNotIn("tek komutla akış yok", self._paket(durum="karar", madde=biten))


class YanlisBulguKapisiTesti(KasaTesti):
    TAM = "bulgu yanlış; dosya: paket.py, dosya: test_paket.py, test 4/4"

    def _engel(self, kanit: str) -> str:
        for ad in ("dogru.py", "paket.py", "test_paket.py"):
            (self.kok / ad).write_text("x = 1\n", encoding="utf-8", newline="\n")
        sorgu.yaz(self.ayar, {"bulgular": [{"ozet": "x", "kanit": "x", "madde": "be-ses-2"}]})
        iz = sorgu_uygula.alinti_izi(self.ayar, "dogru.py:1")
        return sorgu_uygula.kapanis_engeli(self.ayar, "be-ses-2", iz, kanit)

    def test_yanlis_bulgu_testli_duzeltmeyle_kapanir(self) -> None:
        self.assertEqual(self._engel(self.TAM), "")

    def test_eksik_kanit_engel_surer(self) -> None:
        for kanit in (
            "",
            self.TAM.replace("bulgu yanlış", "düzeltildi"),
            self.TAM.replace("4/4", "3/4"),
            self.TAM.replace("4/4", "0/0"),
            self.TAM.replace("dosya: paket.py", "dosya: dogru.py"),
            self.TAM.replace("dosya: paket.py", "dosya: yok.py"),
            self.TAM.replace(", dosya: test_paket.py", ""),
        ):
            self.assertIn("K-0202", self._engel(kanit), kanit)


if __name__ == "__main__":
    unittest.main()
