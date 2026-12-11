"""EKO-IDX-3a: katmanlı bağlam — 0 ekosistem, 1 proje, 2 modül, 3 dosya / sembol, 4 tam içerik."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi.eko import baglam
from yolharitasi.hata import YhHata

GOVDE = "GOVDE_ISARETI"


class BaglamTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        ust = Path(gecici.name).resolve()
        self.kok = ust / "proje"
        self.eko = self.kok / "harita" / "eko"
        self._yaz(".yolharitasi.toml", f"[eko]\nindeks_koku = '{ust / 'indeks'}'\n")
        self._yaz("harita/eko/projeler.toml", '[[proje]]\nad = "kokpit"\naciklama = "web paneli"\n'
                  '[[proje]]\nad = "fatura-araci"\naciklama = "fatura keser"\n')
        self._yaz("pyproject.toml", "[project]\nname = 'ornek'\n")
        self._yaz("src/odeme/fatura.py", f"from src.ortak import para\n\ndef fatura_kes():\n    return '{GOVDE}'\n")
        self._yaz("src/ortak/para.py", "class ParaBirimi:\n    pass\n")
        self._yaz("src/rapor/ozet.py", "def ozet_cikar():\n    pass\n")

    def _yaz(self, ad: str, metin: str) -> Path:
        yol = self.kok / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(metin.encode("utf-8"))
        return yol

    def _baglam(self, soru: str, katman: int) -> baglam.Baglam:
        return baglam.baglam(self.kok, self.eko, soru, katman)

    def test_katman_0_ekosistem_ilgili_proje_onde(self) -> None:
        s = self._baglam("fatura", 0)
        self.assertTrue(s.satirlar[0].startswith("fatura-araci"), s.satirlar)
        self.assertEqual(len(s.satirlar), 2)
        self.assertEqual(s.dosyalar, ())

    def test_katman_1_proje_dil_manifest_ve_ust_klasor(self) -> None:
        metin = self._baglam("", 1).metin()
        self.assertIn("Python 3", metin)
        self.assertIn("pyproject.toml", metin)
        self.assertIn("src/", metin)
        self.assertNotIn("fatura.py", metin)

    def test_katman_2_yalniz_ilgili_modul_ve_bagimliligi(self) -> None:
        s = self._baglam("fatura kesme", 2)
        self.assertEqual(s.satirlar, ("src/odeme · 1 dosya · bağlı: src/ortak",))
        self.assertEqual(s.dosyalar, ())

    def test_katman_2_soru_eslesmezse_butun_moduller(self) -> None:
        moduller = {x.split(" · ")[0] for x in self._baglam("", 2).satirlar}
        self.assertLessEqual({"src/odeme", "src/ortak", "src/rapor"}, moduller)

    def test_katman_3_dosya_ve_sembol_icerik_yok(self) -> None:
        s = self._baglam("fatura", 3)
        self.assertEqual(s.dosyalar, ("src/odeme/fatura.py",))
        self.assertIn("fatura_kes:3", s.metin())
        self.assertNotIn(GOVDE, s.metin())

    def test_sembol_adindan_dosya_bulunur(self) -> None:
        self.assertEqual(self._baglam("ParaBirimi nerede", 3).dosyalar, ("src/ortak/para.py",))

    def test_tam_icerik_yalniz_katman_4(self) -> None:
        for katman in range(4):
            self.assertNotIn(GOVDE, self._baglam("fatura", katman).metin(), katman)
        self.assertIn(GOVDE, self._baglam("fatura", 4).metin())

    def test_katman_4_gizli_ve_ikili_dosya_dokulmez(self) -> None:
        self._yaz("ayar/fatura.env", "ANAHTAR=cokgizli\n")
        self._yaz("ayar/fatura.key", "cokgizli\n")
        self._yaz("ayar/fatura.bin", "cokgizli\0\n")
        metin = self._baglam("fatura", 4).metin()
        self.assertNotIn("cokgizli", metin)
        self.assertIn("ayar/fatura.key", metin)

    def test_katman_4_toplam_boyut_sinirli(self) -> None:
        self._yaz("buyuk/fatura_a.txt", "x" * baglam.ICERIK_SINIRI)
        metin = self._baglam("fatura", 4).metin()
        self.assertLess(len(metin), baglam.ICERIK_SINIRI + 2000)
        self.assertIn("sınır", metin)

    def test_eslesme_yoksa_dosya_yok(self) -> None:
        s = self._baglam("zeplin", 4)
        self.assertEqual(s.dosyalar, ())
        self.assertIn("eşleşen dosya yok", s.metin())

    def test_gecersiz_katman_reddedilir(self) -> None:
        for katman in (-1, 5):
            with self.assertRaises(YhHata):
                self._baglam("fatura", katman)


if __name__ == "__main__":
    unittest.main()
