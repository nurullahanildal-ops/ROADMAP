"""MOT-KOS-100a: `tur:: dis_eylem` maddesi onaysız otomatik yürümez, soru kutuya düşer."""

from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, kutu
from yolharitasi.sira import bekleme_nedeni, imlec

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [ ] **7** Sürümü sosyal medyada paylaş [id:: be-ses-7] ^be-ses-7\n  - tur:: dis_eylem\n"


class DisEylemTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        p.start()
        self.addCleanup(p.stop)
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)

    def neden(self, otomatik: bool = True) -> str | None:
        h = self.harita()
        return bekleme_nedeni(h, h.madde("be-ses-7"), otomatik=otomatik)

    def test_onaysiz_otomatik_bekler(self) -> None:
        self.assertRegex(self.neden() or "", r"^kapı: kişi \(dış eylem")

    def test_onaysiz_imlec_almaz(self) -> None:
        m = imlec(self.harita(), otomatik=True)
        self.assertTrue(m is None or m.id != "be-ses-7")

    def test_onayli_gecer(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace(YAYIN, YAYIN + "  - onay:: kişi 2026-12-04\n"))
        self.assertIsNone(self.neden())

    def test_ret_cevabi_acmaz(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace(YAYIN, YAYIN + "  - onay:: kişi 2026-12-04: hayır\n"))
        self.assertIn("dış eylem", self.neden() or "")

    def test_soru_kutuya_duser(self) -> None:
        self.assertIn("BE-SES-7", kos.askiya_al(self.ayar))
        self.assertEqual(self.harita().madde("be-ses-7").kutu, "?")
        self.assertTrue(any(k["madde"] == "BE-SES-7" for k in kutu.bekleyenler()))

    def test_ic_is_etkilenmez(self) -> None:
        h = self.harita()
        self.assertIsNone(bekleme_nedeni(h, h.madde("be-ses-2"), otomatik=True))


if __name__ == "__main__":
    unittest.main()
