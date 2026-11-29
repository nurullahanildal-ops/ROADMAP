from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import kanit
from yolharitasi.hata import YhHata


class KanitDosyaTesti(unittest.TestCase):
    """`dosya:` kanıtı boşluklu adı (karar notları) ilk boşlukta kesmez (I-0007, MOT-KOS-56 reddi)."""

    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.kok = Path(self._td.name)
        d = self.kok / "yol-haritasi" / "kararlar"
        d.mkdir(parents=True)
        (d / "K-0071 Obsidian gerekli değil (motor çekiyor).md").write_text("x", encoding="utf-8")
        (d / "K-0072 a.md").write_text("x", encoding="utf-8")
        (d / "K-0072 b.md").write_text("x", encoding="utf-8")
        (self.kok / "tek.txt").write_text("x", encoding="utf-8")

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_bosluklu_tam_ad(self) -> None:
        k = "dosya: yol-haritasi/kararlar/K-0071 Obsidian gerekli değil (motor çekiyor).md; ölçüm 611 token"
        self.assertEqual(kanit.denetle(k, self.kok), ["dosya", "ölçüm"])

    def test_tirnakli_ad(self) -> None:
        k = "dosya: `yol-haritasi/kararlar/K-0071 Obsidian gerekli değil (motor çekiyor).md`"
        self.assertEqual(kanit.denetle(k, self.kok), ["dosya"])

    def test_kimlik_oneki_tek_dosya(self) -> None:
        self.assertEqual(kanit.denetle("dosya: yol-haritasi/kararlar/K-0071 notuna yazıldı", self.kok), ["dosya"])

    def test_kimlik_oneki_belirsiz_ya_da_yok(self) -> None:
        with self.assertRaisesRegex(YhHata, "kanıt dosyası yok: yol-haritasi/kararlar/K-0072"):
            kanit.denetle("dosya: yol-haritasi/kararlar/K-0072", self.kok)
        with self.assertRaisesRegex(YhHata, "kanıt dosyası yok: yok.txt"):
            kanit.denetle("dosya: yok.txt, test 3/3", self.kok)
        with self.assertRaisesRegex(YhHata, "kanıt dosyası yok"):
            kanit.denetle("dosya: `yol-haritasi/kararlar/K-0071`", self.kok)

    def test_kesmeli_karar_oneki(self) -> None:
        """MOT-HRT-24a reddi (I-0006): `dosya: …/K-0160` kesmeli adlı karar notunu bulur."""
        d = self.kok / "yol-haritasi" / "kararlar"
        (d / "K-0160 Obsidian kapalıyken VS Code'da yh panelini aç.md").write_text("x", encoding="utf-8")
        self.assertEqual(kanit.denetle("dosya: yol-haritasi/kararlar/K-0160", self.kok), ["dosya"])
        self.assertEqual(
            kanit.denetle("dosya: yol-haritasi/kararlar/K-0160 kararı; test 9/9", self.kok), ["dosya", "test"]
        )

    def test_eski_bicim_bozulmaz(self) -> None:
        self.assertEqual(kanit.denetle("dosya: tek.txt; test 2/2", self.kok), ["dosya", "test"])
        self.assertEqual(kanit.denetle("dosya: tek.txt.", self.kok), ["dosya"])


if __name__ == "__main__":
    unittest.main()
