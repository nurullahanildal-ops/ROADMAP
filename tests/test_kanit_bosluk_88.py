"""MOT-BAS-88: kanıtta boşluklu dosya yolu kesilmez (çapa, satır, noktalama, ardından başka kanıt)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi.hata import YhHata
from yolharitasi.kanit import denetle

AD = "Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım.md"


class BosluklYolTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.kok = Path(self._t.name)
        (self.kok / "alan").mkdir()
        (self.kok / "alan" / AD).write_text("x", encoding="utf-8")

    def tearDown(self) -> None:
        self._t.cleanup()

    def test_ekler_ve_noktalama(self) -> None:
        for son in ("", "#^mot-bas-88", ":5", ":5-9", ".", ")", ";"):
            with self.subTest(son=son):
                self.assertEqual(denetle(f"dosya: alan/{AD}{son}", self.kok), ["dosya"])

    def test_ardindan_baska_kanit(self) -> None:
        self.assertEqual(denetle(f"dosya: alan/{AD}, test 3/3", self.kok), ["dosya", "test"])
        self.assertEqual(denetle(f"dosya: alan/{AD} · 3 test geçti", self.kok), ["dosya", "test"])

    def test_olmayan_yol_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            denetle(f"dosya: alan/yok {AD}", self.kok)


if __name__ == "__main__":
    unittest.main()
