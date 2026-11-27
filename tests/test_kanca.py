from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import devir, kanca


class BaglamOturumTesti(KasaTesti):
    """MOT-KOS-3: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durmaz."""

    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        self.yol = self.ayar.durum_dizini / "baglam.json"

    def test_baslangic_baglam_json_sifirlar(self) -> None:
        """SessionStart önceki oturumdan kalan baglam.json'u siler."""
        self.yol.write_text(json.dumps({"yuzde": 90, "oturum": "eski"}), encoding="utf-8")
        girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(self.kok)}).encode()))
        cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
            self.assertEqual(kanca.main(["baslangic"]), 0)
        self.assertFalse(self.yol.exists())

    def test_oturum_bilinirken_etiketsiz_deger_sayilmaz(self) -> None:
        """Oturum kimliği bilinirken `oturum` alanı olmayan ya da farklı olan baglam.json yok sayılır."""
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bu-oturum"}):
            self.yol.write_text(json.dumps({"yuzde": 89}), encoding="utf-8")
            self.assertIsNone(devir.baglam_oku(self.ayar), "etiketsiz değer sayılmaz")
            self.yol.write_text(json.dumps({"yuzde": 89, "oturum": "baska"}), encoding="utf-8")
            self.assertIsNone(devir.baglam_oku(self.ayar), "başka oturumun değeri sayılmaz")
            self.yol.write_text(json.dumps({"yuzde": 89, "oturum": "bu-oturum"}), encoding="utf-8")
            self.assertEqual(devir.baglam_oku(self.ayar), 89, "aynı oturumun değeri sayılır")
