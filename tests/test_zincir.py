"""Yarım hat zincir kaydı (MOT-BAS-26a): adım yazar, sonraki okur, amaç değişince sonrakiler bayatlar."""

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import zincir


class _Ayar:
    def __init__(self, d: Path) -> None:
        self.durum_dizini = d


class ZincirTest(unittest.TestCase):
    def setUp(self) -> None:
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.ayar = _Ayar(Path(self.t.name))  # type: ignore[arg-type]

    def test_yazar_ve_sonraki_okur(self) -> None:
        zincir.kaydet(self.ayar, "MOT-BAS-2b", "yarim amac", "amaç: oyun\nayrıntı")  # type: ignore[arg-type]
        v = json.loads((Path(self.t.name) / "yarim.json").read_text(encoding="utf-8"))
        a = v["adimlar"]["MOT-BAS-2b"]
        self.assertEqual((a["girdi"], a["ozet"], a["bayat"]), ("yarim amac", "amaç: oyun", False))
        o = zincir.onceki(self.ayar, "MOT-BAS-2d")  # type: ignore[arg-type]
        self.assertEqual(o["kod"] if o else None, "MOT-BAS-2b")
        self.assertEqual(zincir.siradaki(self.ayar), "MOT-BAS-2a")  # type: ignore[arg-type]

    def test_amac_degisince_sonrakiler_bayatlar_ve_siraya_girer(self) -> None:
        for k in ("MOT-BAS-2b", "MOT-BAS-2d", "MOT-BAS-10a", "MOT-BAS-2e", "MOT-BAS-2g"):
            zincir.kaydet(self.ayar, k, "g", f"çıktı {k}")  # type: ignore[arg-type]
        self.assertEqual(zincir.kaydet(self.ayar, "MOT-BAS-2b", "g", f"çıktı {'MOT-BAS-2b'}"), [])  # type: ignore[arg-type]
        bay = zincir.kaydet(self.ayar, "MOT-BAS-2b", "g", "YENİ amaç")  # type: ignore[arg-type]
        self.assertEqual(set(bay), {"MOT-BAS-2d", "MOT-BAS-10a", "MOT-BAS-2e", "MOT-BAS-2g"})
        self.assertEqual(zincir.bayatlar(self.ayar), [k for k in zincir._kodlar() if k in bay])  # type: ignore[arg-type]
        self.assertEqual(zincir.siradaki(self.ayar), "MOT-BAS-2a")  # type: ignore[arg-type]
        zincir.kaydet(self.ayar, "MOT-BAS-2d", "g", "yeni ağaç")  # type: ignore[arg-type]
        self.assertNotIn("MOT-BAS-2d", zincir.bayatlar(self.ayar))  # type: ignore[arg-type]

    def test_bozuk_dosya_bos_kayit(self) -> None:
        (Path(self.t.name) / "yarim.json").write_text("{bozuk", encoding="utf-8")
        self.assertEqual(zincir.oku(self.ayar), {"adimlar": {}})  # type: ignore[arg-type]

    def test_bilinmeyen_adim(self) -> None:
        with self.assertRaises(ValueError):
            zincir.kaydet(self.ayar, "X", "g", "c")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
