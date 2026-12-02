"""MOT-BAS-105: oransız test kanıtı reddedilir; ret mesajı önceki hata yolunu gösterir."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi.hata import YhHata
from yolharitasi.kanit import denetle


class OransizTestTest(unittest.TestCase):
    def test_ret_mesaji_onceki_testi_gosterir(self) -> None:
        with tempfile.TemporaryDirectory() as d, self.assertRaises(YhHata) as c:
            denetle("test 1670/1671", Path(d))
        self.assertIn("1670/1671", str(c.exception))
        self.assertIn("yh kos onceki-test", str(c.exception))

    def test_esit_oran_gecer(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(denetle("test 9/9", Path(d)), ["test"])


if __name__ == "__main__":
    unittest.main()
