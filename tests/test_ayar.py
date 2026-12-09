"""MOT-BEY-12a: kişi düzeyi vekil ayarı (`~/.yolharitasi/kisi.toml` `[vekil] acik`)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi.ayar import Ayar, yukle
from yolharitasi.hata import YhHata

ACIK = "[vekil]\nacik = true\n"
KAPALI = "[vekil]\nacik = false\n"


class VekilAyarTesti(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ev = Path(t.name) / "ev"
        self.kok = Path(t.name) / "proje"
        self.ev.mkdir()
        self.kok.mkdir()
        ortam = mock.patch.dict(os.environ, {"YH_EV": str(self.ev)})
        ortam.start()
        self.addCleanup(ortam.stop)

    def vekil(self, kisi: str | None = None, proje: str = "") -> bool:
        if kisi is not None:
            (self.ev / "kisi.toml").write_text(kisi, encoding="utf-8")
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "t"\nkod = "T"\n' + proje, encoding="utf-8")
        return yukle(self.kok).vekil

    def test_dosya_yoksa_kapali(self) -> None:
        self.assertFalse(self.vekil())

    def test_kisi_acinca_her_projede_acik(self) -> None:
        self.assertTrue(self.vekil(ACIK))

    def test_kisi_kapali(self) -> None:
        self.assertFalse(self.vekil(KAPALI))
        self.assertFalse(self.vekil("[baska]\nx = 1\n"))

    def test_proje_kapatir(self) -> None:
        self.assertFalse(self.vekil(ACIK, KAPALI))

    def test_proje_tek_basina_acamaz(self) -> None:
        self.assertFalse(self.vekil(None, ACIK))

    def test_proje_profili_varsa_vekil_yok(self) -> None:
        self.assertFalse(self.vekil(ACIK, '[kurallar]\nprofil = "tam_otonom"\n'))

    def test_bom_okunur(self) -> None:
        self.assertTrue(self.vekil("﻿" + ACIK))

    def test_bozuk_ya_da_yanlis_tur_hata(self) -> None:
        for metin in ("[vekil\n", '[vekil]\nacik = "false"\n', "vekil = true\n"):
            with self.subTest(metin=metin), self.assertRaises(YhHata):
                self.vekil(metin)


class KodDizini(unittest.TestCase):
    """EKO-CKR-6a: kod kökü haritadan ayrı verilebilir; yazılmazsa bugünkü davranış."""

    def ayar(self, ek: str) -> tuple[Path, Ayar]:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        kok = Path(t.name).resolve() / "harita"
        kok.mkdir()
        (kok / ".yolharitasi.toml").write_text('[proje]\nad = "t"\nkod = "T"\n' + ek, encoding="utf-8")
        return kok, yukle(kok)

    def test_yoksa_kok(self) -> None:
        kok, a = self.ayar("")
        self.assertIsNone(a.kod_dizini)
        self.assertEqual(a.kod_kok, kok)

    def test_goreli_kok_e_gore(self) -> None:
        kok, a = self.ayar('kod_dizini = "../kod"\n')
        self.assertEqual(a.kod_kok, (kok / "../kod").resolve())
        self.assertEqual(a.kok, kok)

    def test_mutlak_yol(self) -> None:
        hedef = Path(tempfile.gettempdir()).resolve() / "yh-kod-x"
        _, a = self.ayar(f'kod_dizini = "{hedef.as_posix()}"\n')
        self.assertEqual(a.kod_kok, hedef)


if __name__ == "__main__":
    unittest.main()
