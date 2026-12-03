"""MOT-AG-2b (F-0043): komutsuz kilometre eskisi gibi kapanır; devir kartı "sınanmadı" uyarısı verir."""

from __future__ import annotations

from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import devir, islem, kapanis, kmkapi
from yolharitasi.bicim import not_ayristir

AJ = "alanlar/UI-UX/Ajanlar ekranı.md"


class KomutsuzKilometreTesti(KasaTesti):
    def _km(self, komut: str = "") -> Path:
        y = islem.kilometre_ac(self.ayar, "Deneme", "ekran hazır", "ajan listesi açılır", dogrulama=komut)
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        return y

    def _bitir(self) -> None:
        islem.bitti(self.ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(self.ayar)

    def test_komutsuz_eskisi_gibi_bitti(self) -> None:
        y = self._km()
        self._bitir()
        on = not_ayristir(y)
        self.assertEqual((on.on_str("ilerleme"), on.on_str("durum")), ("1/1", "bitti"))
        self.assertEqual(kmkapi.bekleyenler(self.ayar), [], "komutsuz kilometre sınama beklemez")
        self.assertTrue(kmkapi.sinanmadi(self.ayar, "Deneme"))

    def test_devir_sinanmadi_uyarisi(self) -> None:
        self._km()
        self._bitir()
        kart = devir.kart(self.ayar, baglam=10, yaz=False)
        self.assertIn("Uyarı   kilometre Deneme sınanmadı", kart)
        self.assertIn("kilometre taşı bitti: Deneme", kart)

    def test_komutlu_kilometrede_uyari_yok(self) -> None:
        self._km("py -m unittest")
        self._bitir()
        self.assertFalse(kmkapi.sinanmadi(self.ayar, "Deneme"))
        self.assertNotIn("sınanmadı", devir.kart(self.ayar, baglam=10, yaz=False))

    def test_bitmeyen_kilometrede_uyari_yok(self) -> None:
        self._km()
        self.assertNotIn("sınanmadı", devir.kart(self.ayar, baglam=10, yaz=False))
        self.assertFalse(kmkapi.sinanmadi(self.ayar, "Yok"), "notu olmayan kilometre uyarmaz")


if __name__ == "__main__":
    import unittest

    unittest.main()
