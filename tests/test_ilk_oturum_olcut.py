"""MOT-BAS-22: yarım projede ilk oturum doğru sıradaki işi bulur; ilk oturum girdi token'ı olaya ve gece raporuna yazılır."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca, kos, olay
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita


def _kanca(ad: str, girdi: dict) -> None:
    g = io.TextIOWrapper(io.BytesIO(json.dumps(girdi).encode()))
    c = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch.object(sys, "stdin", g), mock.patch.object(sys, "stdout", c):
        assert kanca.main([ad]) == 0


class IlkOturumOlcutTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        self.ev = Path(ev.name)
        for yama in (
            mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name}),
            mock.patch("yolharitasi.harita_sayfa.ac", return_value="x"),
            mock.patch("yolharitasi.kanca._limit_tazele_baslat"),
        ):
            yama.start()
            self.addCleanup(yama.stop)
        os.environ.pop("YH_KOS_SURUCU", None)

    def _kayit(self, token: int) -> Path:
        y = self.ev / "oturum.jsonl"
        satir = {"type": "assistant", "message": {"usage": {"input_tokens": token - 10, "cache_read_input_tokens": 4,
                                                             "cache_creation_input_tokens": 4, "output_tokens": 2}}}
        y.write_text(json.dumps(satir) + "\n", encoding="utf-8")
        return y

    def test_ilk_oturum_dogru_isi_bulur_ve_token_raporda(self) -> None:
        ayar = yukle(self.kok)
        from yolharitasi.sira import imlec

        h = Harita.yukle(ayar)
        beklenen = imlec(h).id
        self.assertTrue(beklenen)
        _kanca("baslangic", {"cwd": str(self.kok), "source": "startup", "session_id": "S1"})
        ilk = [k for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "ilk_oturum"]
        self.assertEqual(len(ilk), 1)
        self.assertEqual(ilk[0]["id"], beklenen)
        # örnek yarım kasa: UI-AJN-1b, BE-SES-2'ye bağlı; ilk iş onun önkoşuludur
        self.assertEqual(h.maddeler[beklenen].kod, "BE-SES-2")
        _kanca("bitis", {"cwd": str(self.kok), "session_id": "S1", "transcript_path": str(self._kayit(1234))})
        olc = [k for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "ilk_oturum_olcum"]
        self.assertEqual(olc[-1]["token"], 1234)
        metin = kos.rapor_yaz(ayar, 0, "bitti")
        self.assertIn(f"İlk oturum: sıradaki {h.maddeler[beklenen].kod} · 1234 girdi token'ı", metin)

    def test_baska_oturum_ilk_sayilmaz(self) -> None:
        ayar = yukle(self.kok)
        _kanca("baslangic", {"cwd": str(self.kok), "source": "startup", "session_id": "S1"})
        _kanca("bitis", {"cwd": str(self.kok), "session_id": "S2", "transcript_path": str(self._kayit(500))})
        self.assertFalse([k for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "ilk_oturum_olcum"])
        self.assertIn("- İlk oturum: sıradaki", kos.rapor_yaz(ayar, 0, "bitti"))
        self.assertIn(kos.OLCULEMEDI, kos.rapor_yaz(ayar, 0, "bitti"))
