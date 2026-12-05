"""MOT-BAS-159: testler TEMP'i doldurmasın — tam takım ayrı boş TEMP ile koşar, kalan klasör yakalanır."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from yolharitasi import kanca, kos
from yolharitasi.dosya import gecici_sil

from .ornek import KasaTesti

SIZDIRAN = """import tempfile, unittest

class T(unittest.TestCase):
    def test_a(self):
        tempfile.mkdtemp(prefix="yh-sizan-")
"""

TEMIZ = """import os, stat, tempfile, unittest
from pathlib import Path
from yolharitasi.dosya import gecici_sil

class T(unittest.TestCase):
    def test_a(self):
        d = Path(tempfile.mkdtemp(prefix="yh-temiz-"))
        (d / "nesne").write_text("x")
        os.chmod(d / "nesne", stat.S_IREAD)
        gecici_sil(d)
"""


class GeciciSilTesti(unittest.TestCase):
    def test_salt_okunur_dosyali_klasor_silinir(self) -> None:
        d = Path(tempfile.mkdtemp(prefix="yh-159-"))
        self.addCleanup(gecici_sil, d)
        (d / "alt").mkdir()
        (d / "alt" / "nesne").write_text("x", encoding="utf-8")
        os.chmod(d / "alt" / "nesne", stat.S_IREAD)
        gecici_sil(d)
        self.assertFalse(d.exists())


class KarsilamaTempKokuTesti(unittest.TestCase):
    def test_gecici_klasor_kokunde_kurulum_onerilmez(self) -> None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": ""}), mock.patch.object(kanca, "_bir_kez", return_value=True):
            self.assertIsNone(kanca._karsilama_yeni({"cwd": tempfile.gettempdir()}))
            self.assertIsNotNone(kanca._karsilama_yeni({"cwd": str(Path(tempfile.gettempdir()) / "yeni proje")}))


class TamTakimTempTesti(KasaTesti):
    """Gerçek git kopyası + gerçek alt süreç."""

    def _kur(self, test: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + f"\n[tarif]\ntest = '\"{sys.executable}\" -m unittest discover -s tests -t .'\n",
            encoding="utf-8",
            newline="\n",
        )
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (d / "test_a.py").write_text(test, encoding="utf-8")
        motor = str(Path(kos.__file__).resolve().parent.parent)
        yama = mock.patch.dict(os.environ, {"PYTHONPATH": motor})
        yama.start()
        self.addCleanup(yama.stop)
        for a in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "ilk"]):
            subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _kos(self) -> dict[str, Any]:
        k = kos.tam_takim_baslat(self.ayar, gece=False, madde="mot-x-1")
        assert k is not None
        son = time.time() + 120
        while time.time() < son:
            r = kos.tam_takim_denetle(self.ayar)
            if r is not None:
                self.assertFalse(Path(k["temp"]).exists(), "artıkla birlikte ayrı TEMP de silinir")
                return r
            time.sleep(0.3)
        self.fail("tam takım bitmedi")

    def test_kalan_klasor_yakalanir_sorun_bir_kez_acilir(self) -> None:
        self._kur(SIZDIRAN)
        with mock.patch("yolharitasi.islem.sorun") as sorun:
            r = self._kos()
            self.assertEqual((r["sonuc"], r["artik"]), ("geçti", 1), r)
            self.assertTrue(r["artik_ornek"][0].startswith("yh-sizan-"), r)
            self.assertIn("TEMP artığı 1 öğe", kos.tam_takim_satiri(self.ayar) or "")
            sorun.assert_called_once()
            self.assertEqual(sorun.call_args.args[1], "mot-x-1")
            self._kos()
            sorun.assert_called_once()

    def test_temiz_takimda_artik_yok(self) -> None:
        self._kur(TEMIZ)
        with mock.patch("yolharitasi.islem.sorun") as sorun:
            r = self._kos()
        self.assertEqual(r["sonuc"], "geçti", r)
        self.assertNotIn("artik", r)
        sorun.assert_not_called()


if __name__ == "__main__":
    unittest.main()
