"""MOT-BAS-90: maket görseli varken 'ajan varsayımı' kabulü uyarı verir."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi.gorsel_kontrol import maket_gorselleri, varsayim_uyarisi


class GorselKontrolTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.kok = Path(self._t.name)

    def tearDown(self) -> None:
        self._t.cleanup()

    def _maket(self, *adlar: str) -> None:
        klasor = self.kok / "yol-haritasi" / "maket"
        klasor.mkdir(parents=True)
        for ad in adlar:
            (klasor / ad).write_bytes(b"x")

    def test_gorsel_yoksa_uyari_yok(self) -> None:
        self.assertEqual(maket_gorselleri(self.kok), [])
        self.assertIsNone(varsayim_uyarisi("metro ikinci sekme (ajan varsayımı)", self.kok))

    def test_gorsel_ve_varsayim_uyarir(self) -> None:
        self._maket("pano-1.png", "not.txt")
        self.assertEqual(maket_gorselleri(self.kok), ["pano-1.png"])
        uyari = varsayim_uyarisi("Metro ikinci sekme: Ajan Varsayımı", self.kok)
        self.assertIsNotNone(uyari)
        self.assertIn("pano-1.png", uyari or "")

    def test_varsayim_yoksa_uyari_yok(self) -> None:
        self._maket("pano-1.png")
        self.assertIsNone(varsayim_uyarisi("düzen maketteki gibi", self.kok))


if __name__ == "__main__":
    unittest.main()
