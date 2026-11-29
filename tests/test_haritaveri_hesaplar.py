"""MOT-HRT-36b: pano verisi `alt_serit.hesaplar` (etiket, 5 saat / hafta, sıfırlanma, kurulu mu, şu anki)."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import haritaveri


class HesaplarAlaniTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ev = Path(t.name)

    def _limit(self, hesaplar: dict[str, object]) -> None:
        yol = self.ayar.durum_dizini / "limit.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps({"hesaplar": hesaplar}), encoding="utf-8")

    def test_limit_kaydi_ve_simdiki_hesap(self) -> None:
        simdi = time.time()
        bes, hafta = {"utilization": 40.4, "resetsAt": 9000.0}, {"utilization": 70, "resetsAt": 99000.0}
        self._limit({
            ".claude": {"okundu": simdi, "limitler": {"five_hour": bes, "seven_day": hafta}},
            ".claude-ikinci": {"okundu": 1.0, "limitler": {"five_hour": {"utilization": 5, "resetsAt": 8000.0}}},
        })
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.ev / ".claude-ikinci")}):
            h = haritaveri.alt_serit(self.ayar, [], [])["hesaplar"]
        ana, ikinci = h
        self.assertEqual(ana["etiket"], ".claude")
        self.assertEqual(ana["bes_saat"], {"yuzde": 40, "sifirlanma": 9000.0})
        self.assertEqual(ana["hafta"], {"yuzde": 70, "sifirlanma": 99000.0})
        self.assertFalse(ana["bayat"])
        self.assertFalse(ana["simdiki"])
        self.assertEqual(ikinci["etiket"], ".claude-ikinci")
        self.assertIsNone(ikinci["hafta"])
        self.assertTrue(ikinci["bayat"])
        self.assertTrue(ikinci["simdiki"])
        self.assertIsNone(ana["kurulu"], "hesap dizini ayarda yoksa kurulum bilinmiyor")

    def test_kurulu_mu_ayarli_dizinden(self) -> None:
        d = self.ev / ".claude-b"
        d.mkdir()
        (d / ".credentials.json").write_text("{}", encoding="utf-8")
        ayar = self.ayar
        ayar.ham.setdefault("kos", {})["hesaplar"] = [str(d)]
        h = haritaveri.alt_serit(ayar, [], [])["hesaplar"]
        self.assertEqual([x["etiket"] for x in h], [".claude-b"])
        self.assertIs(h[0]["kurulu"], False)  # yh kurulu değil
        self.assertIsNone(h[0]["bes_saat"])

    def test_veri_yoksa_bos(self) -> None:
        self.assertEqual(haritaveri.alt_serit(self.ayar, [], [])["hesaplar"], [])


if __name__ == "__main__":
    unittest.main()
