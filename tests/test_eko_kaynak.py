"""EKO-VRZ-2a: kaynak adaptörü, sahte bir arbiter deposuna karşı."""

import tempfile
import unittest
from pathlib import Path

from yolharitasi.ayar import AYAR_ADI, yukle
from yolharitasi.eko import kaynak

SAHTE = """
from dataclasses import dataclass


@dataclass(frozen=True)
class Need:
    kind: str
    vram: int
    commit: int


def snapshot():
    return {"vram_free": 4000, "vram_total": 8000, "commit_free": None, "commit_limit": None}


def need_for(kind):
    return Need(kind, {"kucuk": 1000, "buyuk": 6000}.get(kind, 0), 0)


def fits(need, snap):
    return snap["vram_free"] >= need.vram
"""


class KaynakTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name) / "bu"
        self.oteki = Path(gecici.name) / "oteki"
        self.kok.mkdir()
        self.oteki.mkdir()

    def _ayar(self, ek: str = '[[motor]]\nad = "VAREZ"\nkok = "../oteki"\n'):
        (self.kok / AYAR_ADI).write_text(ek, encoding="utf-8")
        return yukle(self.kok)

    def _arbiter(self, metin: str = SAHTE) -> None:
        klasor = self.oteki / "varez" / "resources"
        klasor.mkdir(parents=True)
        (self.oteki / "varez" / "__init__.py").write_text("", encoding="utf-8")
        (klasor / "__init__.py").write_text("", encoding="utf-8")
        (klasor / "arbiter.py").write_text(metin, encoding="utf-8")

    def test_olcum_ve_karar(self) -> None:
        self._arbiter()
        ayar = self._ayar()
        k = kaynak.oku(ayar, "kucuk")
        self.assertTrue(k.var, k.neden)
        self.assertEqual(k.durum["vram_free"], 4000)
        self.assertEqual(k.ihtiyac, {"vram": 1000, "commit": 0})
        self.assertIs(k.sigar, True)
        self.assertIs(kaynak.oku(ayar, "buyuk").sigar, False)

    def test_tur_verilmezse_yalniz_olcum_ve_depoya_yazmaz(self) -> None:
        self._arbiter()
        k = kaynak.oku(self._ayar())
        self.assertTrue(k.var, k.neden)
        self.assertIsNone(k.ihtiyac)
        self.assertIsNone(k.sigar)
        self.assertEqual(list(self.oteki.rglob("*.pyc")), [])

    def test_motor_kaydi_yoksa_sessizce_yok(self) -> None:
        k = kaynak.oku(self._ayar(""))
        self.assertFalse(k.var)
        self.assertIn("[[motor]]", k.neden)

    def test_arbiter_dosyasi_yoksa(self) -> None:
        k = kaynak.oku(self._ayar())
        self.assertFalse(k.var)
        self.assertIn("arbiter dosyası yok", k.neden)

    def test_bozuk_arbiter_hata_firlatmaz(self) -> None:
        self._arbiter("raise RuntimeError('bozuk')\n")
        k = kaynak.oku(self._ayar())
        self.assertFalse(k.var)
        self.assertIn("bozuk", k.neden)


if __name__ == "__main__":
    unittest.main()
