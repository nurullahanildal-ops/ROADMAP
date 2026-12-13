"""2026-12-10: ders dizini her derste büyüyordu, küçülten yoktu; açılış bütçesi (TASARIM §17, 25 KB) ana dalda aşıldı,
laptopun bütün ekip dalları birleşik hâlde bütçe testinde kırıldı. Dizin sınırı aşınca en eski ders satırları
`arsiv/00_INDEX.md`'ye taşınır: açılışta okunmaz, ders notları yerinde kalır."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import bilgi


class DersIndeksArsivTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.kok = Path(self._tmp.name)
        self.indeks = self.kok / "00_INDEX.md"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def satirlar(self, n: int) -> list[str]:
        return ["# Hafıza dersleri", "", *[f"- [[Ders {i:03d}]] — belirti {i:03d} " + "x" * 60 for i in range(n)]]

    def test_sinir_altinda_dokunmaz(self) -> None:
        self.assertEqual(bilgi.indeks_yaz(self.indeks, self.satirlar(3), sinir=10_000), 0)
        self.assertFalse((self.kok / "arsiv").exists())
        self.assertEqual(self.indeks.read_text(encoding="utf-8").count("- [["), 3)

    def test_sinir_asilinca_en_eskiler_arsive_tasinir(self) -> None:
        tasinan = bilgi.indeks_yaz(self.indeks, self.satirlar(40), sinir=2_000)
        self.assertGreater(tasinan, 0)
        self.assertLessEqual(self.indeks.stat().st_size, 2_000)
        metin = self.indeks.read_text(encoding="utf-8")
        self.assertIn("[[Ders 039]]", metin, "en yeni ders dizinde kalır")
        self.assertNotIn("[[Ders 000]]", metin)
        self.assertIn("arsiv/00_INDEX.md", metin, "dizin arşivi gösterir")
        arsiv = (self.kok / "arsiv" / "00_INDEX.md").read_text(encoding="utf-8")
        self.assertIn("[[Ders 000]]", arsiv)
        self.assertEqual(metin.count("- [[") + arsiv.count("- [["), 40, "ders kaybolmaz")
        # ikinci taşıma arşive eklenir, eski satırları silmez; dizin notu tek kalır
        bilgi.indeks_yaz(self.indeks, [*metin.splitlines(), *self.satirlar(60)[42:]], sinir=2_000)
        metin2 = self.indeks.read_text(encoding="utf-8")
        arsiv2 = (self.kok / "arsiv" / "00_INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(metin2.count("- [[") + arsiv2.count("- [["), 60)
        self.assertEqual(metin2.count("arsiv/00_INDEX.md"), 1)
        self.assertEqual(arsiv2.count("# "), 1, "arşiv başlığı tek")

    def test_arsiv_notu_boyuta_sayilir_bos_satir_birikmez(self) -> None:
        """2026-12-11: boyut notsuz ölçülüyor, not sonra ekleniyordu; dizin sınırı not kadar aştı. Her yazım bir boş satır
        da ekliyordu."""
        bilgi.indeks_yaz(self.indeks, self.satirlar(40), sinir=2_000)
        for i in range(40, 50):
            metin = self.indeks.read_text(encoding="utf-8")
            bilgi.indeks_yaz(self.indeks, [*metin.splitlines(), f"- [[Ders {i:03d}]] — " + "y" * 30], sinir=2_000)
            self.assertLessEqual(self.indeks.stat().st_size, 2_000)
        metin = self.indeks.read_text(encoding="utf-8")
        self.assertNotIn("\n\n\n", metin)
        self.assertEqual(metin.count("arsiv/00_INDEX.md"), 1)

    def test_depo_dizini_sinirda(self) -> None:
        kok = Path(__file__).resolve().parent.parent / "yol-haritasi" / "hafiza" / "00_INDEX.md"
        self.assertLessEqual(kok.stat().st_size, bilgi.INDEKS_SINIR)


if __name__ == "__main__":
    unittest.main()
