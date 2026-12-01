"""MOT-KOS-60c: kapı kapalıyken `[/]` son evre maddesi imleç olmaz; devir kartı `[ ]`'e çevirir, nedenini yazar."""
from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import devir, olay
from yolharitasi.sira import imlec

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [/] **6** Yayın hazırlığı [id:: be-ses-6] ^be-ses-6\n  - evre:: son\n"


class SonEvreImlecTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)

    def test_kapi_kapaliyken_imlec_olmaz(self) -> None:
        m = imlec(self.harita())
        self.assertTrue(m is None or m.id != "be-ses-6")

    def test_kapi_aciksa_imlec_olur(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")
        self.assertEqual(imlec(self.harita()).id, "be-ses-6")

    def test_devir_karti_geri_alir_ve_nedeni_yazar(self) -> None:
        k = devir.kart(self.ayar, baglam=10, yaz=True)
        self.assertEqual(self.harita().madde("be-ses-6").kutu, " ")
        self.assertIn("son evre kapısı kapalı", k)


if __name__ == "__main__":
    unittest.main()
