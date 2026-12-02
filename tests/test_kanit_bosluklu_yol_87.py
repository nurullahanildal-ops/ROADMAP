"""MOT-BAS-87: kanıtta boşluklu dosya yolu `#çapa` / `:satır` ekiyle de tanınır."""

import tempfile
import unittest
from pathlib import Path

from yolharitasi import kanit
from yolharitasi.hata import YhHata


class BoslukluYol(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.kok = Path(self.tmp.name)
        (self.kok / "not").mkdir()
        (self.kok / "not" / "Hat 12 — uzun ad.md").write_text("x", encoding="utf-8")

    def test_capa_ve_satir_eki(self) -> None:
        for ek in ("", "#^mot-bas-87", ":40", ":40-50", "; test 3/3", ", ve"):
            self.assertIn("dosya", kanit.denetle(f"dosya: not/Hat 12 — uzun ad.md{ek}", self.kok), ek)

    def test_olmayan_yol_hala_hata(self) -> None:
        with self.assertRaises(YhHata):
            kanit.denetle("dosya: not/Yok dosya.md#^x", self.kok)


if __name__ == "__main__":
    unittest.main()
