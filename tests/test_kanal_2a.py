"""MOT-KOS-98a: `[kanal] motor = "komut"` yeni soruda stdin JSON ile çağrılır, hata olay günlüğüne yazılır."""

from __future__ import annotations

import dataclasses
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanal, kutu, olay
from yolharitasi.ayar import kanal_komut
from yolharitasi.hata import YhHata

YAKALA = "import sys; open(sys.argv[1], 'w', encoding='utf-8').write(sys.stdin.read())"


class KanalTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        p.start()
        self.addCleanup(p.stop)
        self.cikti = Path(ev.name) / "alinan.json"

    def _ayar(self, komut: str | None, **kanal_ek: object):
        kanal_tablo: dict[str, object] = dict(kanal_ek)
        if komut is not None:
            kanal_tablo["motor"] = komut
        return dataclasses.replace(self.ayar, ham={**self.ayar.ham, "kanal": kanal_tablo})

    def _sahte(self, kod: str) -> str:
        return f'"{sys.executable}" -c "{kod}" "{self.cikti}"'

    def _hatalar(self) -> list[dict]:
        yol = self.ayar.durum_dizini / olay.GUNLUK
        if not yol.exists():
            return []
        satirlar = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
        return [s for s in satirlar if s.get("olay") == "kanal_hata"]

    def test_komut_okunur(self) -> None:
        self.assertIsNone(kanal_komut({}))
        self.assertIsNone(kanal_komut({"kanal": {"motor": "  "}}))
        self.assertEqual(kanal_komut({"kanal": {"motor": " x "}}), "x")
        with self.assertRaises(YhHata):
            kanal_komut({"kanal": {"motor": 5}})
        with self.assertRaises(YhHata):
            kanal_komut({"kanal": "x"})

    def test_yeni_soru_komuta_stdin_json_gider(self) -> None:
        ayar = self._ayar(self._sahte(YAKALA))
        kayit = kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A", madde="X-1")
        gelen = json.loads(self.cikti.read_text(encoding="utf-8"))
        self.assertEqual(gelen["kimlik"], kayit["kimlik"])
        self.assertEqual(gelen["soru"], "Hangisi?")
        self.assertEqual(gelen["secenekler"], ["A", "B"])
        self.assertEqual(self._hatalar(), [])

    def test_ayni_soru_ikinci_kez_gonderilmez(self) -> None:
        ayar = self._ayar(self._sahte(YAKALA))
        kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A", madde="X-1")
        self.cikti.unlink()
        kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A", madde="X-1")
        self.assertFalse(self.cikti.exists())
        self.assertEqual(len(kutu.bekleyenler()), 1)

    def test_komut_yoksa_sessiz(self) -> None:
        ayar = self._ayar(None)
        kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A")
        self.assertEqual(len(kutu.bekleyenler()), 1)
        self.assertEqual(self._hatalar(), [])

    def test_komut_hatasi_olaya_yazilir_soru_kalir(self) -> None:
        ayar = self._ayar(f'"{sys.executable}" -c "import sys; sys.stderr.write(\'bot kapali\'); sys.exit(3)"')
        kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A")
        self.assertEqual(len(kutu.bekleyenler()), 1)
        (h,) = self._hatalar()
        self.assertIn("çıkış 3", h["hata"])
        self.assertIn("bot kapali", h["hata"])

    def test_zaman_asimi_olaya_yazilir(self) -> None:
        ayar = self._ayar(f'"{sys.executable}" -c "import time; time.sleep(5)"')
        with mock.patch.object(kanal, "ZAMAN_ASIMI", 0.5):
            kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A")
        (h,) = self._hatalar()
        self.assertIn("TimeoutExpired", h["hata"])

    def test_gecersiz_ayar_olaya_yazilir(self) -> None:
        ayar = dataclasses.replace(self.ayar, ham={**self.ayar.ham, "kanal": {"motor": 5}})
        kanal.ekle_ve_gonder(ayar, "Hangisi?", ["A", "B"], "A")
        self.assertEqual(len(self._hatalar()), 1)


if __name__ == "__main__":
    unittest.main()
