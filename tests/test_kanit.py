from __future__ import annotations

import contextlib
import tempfile
import unittest
from pathlib import Path

from yolharitasi import is_agaci, kanit
from yolharitasi.hata import YhHata


class IsAgaciKanitTesti(unittest.TestCase):
    """MOT-DVR-22: iş ağacında yeni yazılan dosya, ana kökten verilen `dosya:` kanıtında kabul edilir."""

    def setUp(self) -> None:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.kok = Path(td.name).resolve()
        self.wt = self._agac("a-1")
        (self.wt / "tests").mkdir()
        (self.wt / "tests" / "yeni.py").write_text("x", encoding="utf-8")

    def _agac(self, kod: str, isaretli: bool = True) -> Path:
        wt = self.kok / is_agaci.DIZIN / kod
        wt.mkdir(parents=True)
        if isaretli:
            (wt / is_agaci.ISARET).write_text('{"kod": "A-1"}', encoding="utf-8")
        return wt

    def test_yeni_dosya_kabul(self) -> None:
        for k in ("dosya: tests/yeni.py", "dosya: `tests/yeni.py`", "dosya: tests/yeni.py:3 eklendi"):
            self.assertEqual(kanit.denetle(k, self.kok), ["dosya"], k)
        self.assertEqual(kanit.dosya_yollari("dosya: `tests/yeni.py`", self.kok), [self.wt / "tests" / "yeni.py"])

    def test_ana_kok_once(self) -> None:
        (self.kok / "tests").mkdir()
        (self.kok / "tests" / "yeni.py").write_text("x", encoding="utf-8")
        self.assertEqual(kanit.dosya_yollari("dosya: tests/yeni.py", self.kok), [self.kok / "tests" / "yeni.py"])

    def test_isaretsiz_klasor_sayilmaz(self) -> None:
        (self._agac("b-2", isaretli=False) / "baska.txt").write_text("x", encoding="utf-8")
        for k in ("dosya: baska.txt", "dosya: `baska.txt`"):
            with self.assertRaisesRegex(YhHata, "kanıt dosyası yok: baska.txt"):
                kanit.denetle(k, self.kok)

    def test_agac_icinden_yalniz_kendi_agaci(self) -> None:
        (self._agac("b-2") / "oteki.txt").write_text("x", encoding="utf-8")
        with contextlib.chdir(self.wt):
            self.assertEqual(kanit.denetle("dosya: tests/yeni.py", self.kok), ["dosya"])
            with self.assertRaisesRegex(YhHata, "kanıt dosyası yok: oteki.txt"):
                kanit.denetle("dosya: oteki.txt", self.kok)


if __name__ == "__main__":
    unittest.main()
