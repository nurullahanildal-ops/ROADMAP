from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca, suzgec


def _calistir(cwd: Path, olay: str, **ek: object) -> dict:
    girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(cwd), "prompt": "devam", **ek}).encode()))
    cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
        assert kanca.main([olay]) == 0
    cikti.flush()
    ham = cikti.buffer.getvalue().decode("utf-8")
    return json.loads(ham) if ham else {}


def _baglam(c: dict) -> str:
    return c.get("hookSpecificOutput", {}).get("additionalContext", "")


class HaritadanCevapTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        for y in (mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name, "YH_KOS_SURUCU": ""}),
                  mock.patch("yolharitasi.kanca._limit_tazele_baslat"),
                  mock.patch("yolharitasi.harita_sayfa.ac", return_value="x")):
            y.start()
            self.addCleanup(y.stop)

    def _cevapla(self, metin: str = "evet, her ajanda") -> str:
        return suzgec.cevap(self.ayar, "ui-ajn-2a", metin)["karar"]

    def test_cevap_yokken_sessiz(self) -> None:
        self.assertNotIn("haritadan cevap", _baglam(_calistir(self.kok, "istek")))

    def test_istekte_bir_kez_iletilir(self) -> None:
        kid = self._cevapla()
        ilk = _baglam(_calistir(self.kok, "istek"))
        self.assertIn("haritadan cevap:", ilk)
        self.assertIn("evet, her ajanda", ilk)
        self.assertIn(kid, ilk)
        self.assertNotIn("haritadan cevap", _baglam(_calistir(self.kok, "istek")))

    def test_oturum_acilisinda_iletilir_sonra_istekte_tekrarlanmaz(self) -> None:
        self._cevapla()
        self.assertIn("haritadan cevap:", _baglam(_calistir(self.kok, "baslangic", source="startup")))
        self.assertNotIn("haritadan cevap", _baglam(_calistir(self.kok, "istek")))

    def test_yeni_cevap_yine_iletilir(self) -> None:
        self._cevapla("bekle")
        _calistir(self.kok, "istek")
        self._cevapla("evet, her ajanda")
        self.assertIn("evet, her ajanda", _baglam(_calistir(self.kok, "istek")))

    def test_kos_surucusunun_alt_oturumu_almaz(self) -> None:
        self._cevapla()
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            self.assertEqual(_baglam(_calistir(self.kok, "istek")), "")
        self.assertIn("haritadan cevap:", _baglam(_calistir(self.kok, "istek")))

    def test_eski_cevap_dusmez(self) -> None:
        from yolharitasi import olay

        self._cevapla()
        yol = self.ayar.durum_dizini / olay.GUNLUK
        kayitlar = [json.loads(x) for x in yol.read_text(encoding="utf-8").splitlines() if x.strip()]
        for k in kayitlar:
            if k.get("olay") == "cevap":
                k["zaman"] = "2020-01-01T00:00:00+00:00"
        yol.write_text("\n".join(json.dumps(k, ensure_ascii=False) for k in kayitlar) + "\n", encoding="utf-8", newline="\n")
        self.assertNotIn("haritadan cevap", _baglam(_calistir(self.kok, "istek")))
