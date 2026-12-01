"""MOT-KOS-60b: kişi cevabı ve panel isteği son evre maddesini öne çekmez."""
from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import olay
from yolharitasi.sira import one_alinanlar, sirala, tam_sira

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [ ] **6** Yayın hazırlığı [id:: be-ses-6] ^be-ses-6\n  - evre:: son\n"


class SonEvreOneAlmaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")  # kapı açık: madde sırada

    def _son_sirada_en_sonda(self) -> None:
        h = self.harita()
        s = [m.id for m in sirala(h)]
        self.assertIn("be-ses-6", s)
        self.assertEqual(s[-1], "be-ses-6")
        t = tam_sira(h)
        self.assertEqual(max(t, key=lambda k: t[k]), "be-ses-6")

    def test_cevap_son_evreyi_one_cekmez(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "cevap", id="be-ses-6", ayni=[])
        self._son_sirada_en_sonda()

    def test_panel_istegi_son_evreyi_one_cekmez(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "istek_madde", madde="be-ses-6")
        self._son_sirada_en_sonda()

    def test_one_alinanlarda_son_evre_yok(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "cevap", id="be-ses-6", ayni=[])
        olay.yaz(self.ayar.durum_dizini, "istek_madde", madde="be-ses-6")
        self.assertNotIn("be-ses-6", one_alinanlar(self.harita()))


if __name__ == "__main__":
    unittest.main()
