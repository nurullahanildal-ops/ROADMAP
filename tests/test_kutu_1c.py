"""MOT-KOS-97c: süzgeç, kapı ve koşu durma soruları soru kutusuna yazılır."""

from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, kutu, suzgec


class KutuyaYazTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        p.start()
        self.addCleanup(p.stop)

    def test_suzgec_sorusu_kutuya_dusar(self) -> None:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün", "90 gün"], "30 gün")
        (k,) = kutu.bekleyenler()
        self.assertEqual(k["soru"], "Liste kaç gün tutulsun?")
        self.assertEqual(k["secenekler"], ["30 gün", "7 gün"])
        self.assertEqual(k["oneri"], "30 gün")
        self.assertEqual(k["madde"], "BE-SES-2")
        self.assertEqual(k["proje"], self.kok.name)

    def test_ayni_soru_iki_kez_yazilmaz(self) -> None:
        for _ in range(2):
            suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "7 gün", geri_donussuz=True)
        self.assertEqual(len(kutu.bekleyenler()), 1)

    def test_kapi_sorusu_kutuya_dusar(self) -> None:
        self.assertIn("BE-SES-5", kos.askiya_al(self.ayar))
        k = next(x for x in kutu.bekleyenler() if x["madde"] == "BE-SES-5")
        self.assertIn("BE-SES-5", k["soru"])
        self.assertEqual(len(k["secenekler"]), 2)
        self.assertIn(k["oneri"], k["secenekler"])

    def test_kutu_hatasi_soruyu_dusurmez(self) -> None:
        with mock.patch("yolharitasi.kutu.ekle", side_effect=RuntimeError("disk dolu")):
            s = suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "7 gün")
        self.assertEqual(s.karar, "SOR")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "?")
        self.assertEqual(kutu.bekleyenler(), [])


if __name__ == "__main__":
    unittest.main()
