from __future__ import annotations

import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca


def _calistir(cwd: Path, kaynak: str = "startup") -> dict:
    girdi = io.TextIOWrapper(io.BytesIO(json.dumps({"cwd": str(cwd), "source": kaynak}).encode()))
    cikti = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "stdout", cikti):
        assert kanca.main(["baslangic"]) == 0
    cikti.flush()
    ham = cikti.buffer.getvalue().decode("utf-8")
    return json.loads(ham) if ham else {}


class KarsilamaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        self.ev = Path(ev.name)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        acma = mock.patch("yolharitasi.harita_sayfa.ac", return_value="x")
        self.ac = acma.start()
        self.addCleanup(acma.stop)
        sur = mock.patch("yolharitasi.kanca._limit_tazele_baslat")
        sur.start()
        self.addCleanup(sur.stop)

    def test_ilk_oturum_tanitim_ve_harita_sonra_sessiz(self) -> None:
        c = _calistir(self.kok)
        ek = c["systemMessage"]
        self.assertIn("Sonraki adım", ek)
        self.assertEqual(self.ac.call_count, 1)
        c2 = _calistir(self.kok)
        self.assertNotIn("Sonraki adım", c2["systemMessage"])
        self.assertEqual(self.ac.call_count, 1, "ikinci oturumda harita açılmaz")

    def test_resume_karsilamaz(self) -> None:
        c = _calistir(self.kok, "resume")
        self.assertNotIn("Sonraki adım", c["systemMessage"])
        self.assertEqual(self.ac.call_count, 0)

    def test_kurulu_olmayan_projede_bir_kez_kur_onerisi(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            c = _calistir(Path(d))
            self.assertIn("/yh-kur", c["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(_calistir(Path(d)), {})


class TarayiciKapaliTesti(KasaTesti):
    def test_yh_tarayici_0_iken_acici_cagrilmaz(self) -> None:
        from yolharitasi import harita_sayfa

        wb = mock.Mock(return_value=True)
        with mock.patch.dict(os.environ, {"YH_TARAYICI": "0"}), mock.patch.object(harita_sayfa, "ACICI", wb):
            s = harita_sayfa.ac(self.kok / "x.html", wb)
            harita_sayfa.ac(self.kok / "x.html", harita_sayfa.ACICI)
        wb.assert_not_called()
        self.assertIn("açılamadı", s)
