"""MOT-HRT-1e: harita veri dosyası `saglik` (son başarılı test / lint / tip) ve Tarif."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import haritaveri, kanit, katman, olay


class SaglikTesti(KasaTesti):
    def test_cikti_sayisi(self) -> None:
        self.assertEqual(kanit.cikti_sayisi("Ran 42 tests in 3.1s\n\nOK"), 42)
        self.assertEqual(kanit.cikti_sayisi("12 passed in 1s"), 12)
        self.assertEqual(kanit.cikti_sayisi("Success: no issues found in 30 source files"), 30)
        self.assertIsNone(kanit.cikti_sayisi("All checks passed!"))

    def test_bos(self) -> None:
        self.assertEqual(haritaveri.veri(self.ayar, self.harita())["saglik"], {})

    def test_olaydan_saglik_ve_tarif(self) -> None:
        olay.yaz(
            self.ayar.durum_dizini,
            "bitti",
            id="x",
            komutlar=["py -m unittest discover", "uvx ruff check ."],
            sonuclar=[{"komut": "py -m unittest discover", "sayi": 7}, {"komut": "uvx ruff check .", "sayi": None}],
        )
        s = haritaveri.veri(self.ayar, self.harita())["saglik"]
        self.assertEqual(s["test"]["sayi"], 7)
        self.assertTrue(s["test"]["son"])
        self.assertIsNone(s["lint"]["sayi"])
        self.assertNotIn("tip", s)
        yol = katman.tarif_yaz(self.ayar)
        self.assertIn("· 7", yol.read_text(encoding="utf-8"))

    def test_bitti_sayiyi_olaya_yazar(self) -> None:
        with mock.patch.object(kanit, "komut_calistir", return_value=(True, "Ran 5 tests in 1s\n\nOK")):
            sonuc = [("Ran 5 tests in 1s\n\nOK", kanit.cikti_sayisi("Ran 5 tests in 1s\n\nOK"))]
        self.assertEqual(sonuc[0][1], 5)
