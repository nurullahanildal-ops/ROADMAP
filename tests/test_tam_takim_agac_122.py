"""MOT-BAS-122 (ders "Tam takım kırığı commitsiz düzeltmeden"): HEAD kopyasında düşen testler çalışma ağacında geçiyorsa
kırık commitsizdir; kod düzeltme sorunu açılmaz, commit dışı dosyalar kayda geçer."""

from __future__ import annotations

import subprocess
import sys
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, olay, tam_takim_agac

PY = sys.executable


class KimlikTesti(unittest.TestCase):
    def test_dusen_satirlari_kimlige_cevrilir(self) -> None:
        self.assertEqual(
            tam_takim_agac.test_kimlikleri(
                ["test_x (tests.test_a.A.test_x)", "tests.test_b (sonuçsuz, çıkış 3)", "test_x (tests.test_a.A.test_x)"]
            ),
            ["tests.test_a.A.test_x", "tests.test_b"],
        )

    def test_cozulemeyen_satir_karar_vermez(self) -> None:
        self.assertIsNone(tam_takim_agac.test_kimlikleri(["parça 1 sonuçsuz: Traceback"]))
        self.assertIsNone(tam_takim_agac.test_kimlikleri(["test_x (tests.test_a.A.test_x)", "parça 2 sonuçsuz: x"]))
        self.assertIsNone(tam_takim_agac.test_kimlikleri([]))

    def test_agacta_gecer_kosu_sonucuna_bakar(self) -> None:
        ayar: Any = mock.Mock(kod_kok=Path("."))
        dusen = ["test_x (tests.test_a.A.test_x)"]
        self.assertTrue(tam_takim_agac.agacta_gecer(ayar, dusen, lambda k, i, z: (0, "Ran 1 test in 0.1s\n\nOK")))
        self.assertFalse(tam_takim_agac.agacta_gecer(ayar, dusen, lambda k, i, z: (1, "Ran 1 test in 0.1s\nFAILED")))
        self.assertFalse(tam_takim_agac.agacta_gecer(ayar, dusen, lambda k, i, z: (0, "Ran 0 tests in 0.0s\n")))
        self.assertIsNone(tam_takim_agac.agacta_gecer(ayar, ["parça 1 sonuçsuz: x"], lambda k, i, z: (0, "")))


class CommitsizKirikTesti(KasaTesti):
    """Gerçek git: test commit'li, onu geçiren kod değişikliği commit dışı."""

    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + f"\n[tarif]\ntest = '\"{PY}\" -m unittest discover -s tests -t .'\n\n[kos]\ntam_takim_paralel = 1\n",
            encoding="utf-8",
            newline="\n",
        )
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (self.kok / "deger.py").write_text("SAYI = 1\n", encoding="utf-8")
        (d / "test_deger.py").write_text(
            "import unittest\n\nimport deger\n\nclass D(unittest.TestCase):\n    def test_iki(self):\n"
            "        self.assertEqual(deger.SAYI, 2)\n",
            encoding="utf-8",
        )
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "test commit'li")

    def _git(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _bekle(self) -> dict[str, Any]:
        son = time.time() + 120
        while time.time() < son:
            r = kos.tam_takim_denetle(self.ayar)
            if r is not None:
                return r
            time.sleep(0.3)
        self.fail("tam takım bitmedi")

    def test_agacta_gecen_kirik_sorun_acmaz_commit_disini_yazar(self) -> None:
        (self.kok / "deger.py").write_text("SAYI = 2\n", encoding="utf-8")  # düzeltme ağaçta, commit dışı
        with mock.patch("yolharitasi.islem.sorun") as sorun:
            kos.tam_takim_baslat(self.ayar, gece=False, madde="mot-x-1")
            r = self._bekle()
        self.assertEqual((r["sonuc"], r["basarisiz"]), ("kırık", 1), r)
        self.assertTrue(r.get("commitsiz"), r)
        self.assertIn("deger.py", r["commit_disi"])
        sorun.assert_not_called()
        son = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_tam_takim"][-1]
        self.assertTrue(son.get("commitsiz"))
        self.assertIn("commitsiz: düşen testler ağaçta geçiyor", kos.tam_takim_satiri(self.ayar) or "")

    def test_agacta_da_duserse_sorun_acilir(self) -> None:
        with mock.patch("yolharitasi.islem.sorun") as sorun:
            kos.tam_takim_baslat(self.ayar, gece=False, madde="mot-x-1")
            r = self._bekle()
        self.assertEqual(r["sonuc"], "kırık", r)
        self.assertNotIn("commitsiz", r)
        sorun.assert_called_once()
        self.assertEqual(sorun.call_args.args[3], "hata")


if __name__ == "__main__":
    unittest.main()
