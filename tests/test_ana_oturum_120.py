"""MOT-BAS-120: korunan yola dokunan onaylı madde işçiye (alt ajan) gitmez; paket ana oturumu (bu sohbet) söyler."""

from __future__ import annotations

import os
import shutil
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos
from yolharitasi.harita import Harita


class AnaOturumYonlendirmeTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-AO", "Ana oturum", "BE")
        self.korunan = islem.ekle(
            self.ayar,
            "BE-AO",
            "Rehberi korunan yola yaz",
            alanlar={"kabul": "dosya var", "dosyalar": "ayar.py", "onay": "kişi 2026-12-03: evet"},
        )
        self.duz = islem.ekle(self.ayar, "BE-AO", "Düz iş", alanlar={"kabul": "çıktı", "dosyalar": "motor/x.py"})
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def madde(self, kimlik: str):  # type: ignore[no-untyped-def]
        return Harita.yukle(self.ayar).madde(kimlik)

    def test_korunan_yol_ana_oturum_gerekir(self) -> None:
        self.assertTrue(kos.ana_oturum_gerekir(self.ayar, self.madde(self.korunan)))
        self.assertFalse(kos.ana_oturum_gerekir(self.ayar, self.madde(self.duz)))

    def test_yurut_satiri_ana_her_zaman_bu_sohbet(self) -> None:
        self.assertEqual(kos.yurut_satiri("sonnet", "medium", "", ana=True), kos.ANA_OTURUM)
        self.assertEqual(kos.yurut_satiri("opus", "high", "haiku", ana=True), kos.ANA_OTURUM)
        self.assertTrue(kos.ANA_OTURUM.startswith("yürüt: bu sohbet"))

    def test_yurut_korunan_maddeyi_alt_ajana_vermez(self) -> None:
        kod = str(self.madde(self.korunan).kod)
        self.assertEqual(kos.yurut(self.ayar, self.korunan, "opus"), f"{kod} {kos.ANA_OTURUM}")
        self.assertEqual(kos.yurut(self.ayar, self.korunan, ""), f"{kod} {kos.ANA_OTURUM}")
        self.assertIn("alt ajan", kos.yurut(self.ayar, self.duz, "opus"))

    def test_paket_korunan_maddede_ana_oturum_yazar(self) -> None:
        h = Harita.yukle(self.ayar)
        p = kos.paket(self.ayar, h, h.madde(self.korunan), "opus")
        self.assertIn(kos.ANA_OTURUM, p)
        self.assertNotIn("yürüt: alt ajan", p)
        p2 = kos.paket(self.ayar, h, h.madde(self.duz), "opus")
        self.assertIn("yürüt: alt ajan", p2)

