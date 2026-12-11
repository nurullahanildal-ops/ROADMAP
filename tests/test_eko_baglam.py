"""EKO-IDX-3a/3b: katmanlı bağlam (0–4) ve hata bağlamı (iz → modül → dosya → etkilenen → karar / belge)."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from yolharitasi import cli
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

    def test_paket_satirlari_aralik_verir_ve_eko_yoksa_susar(self) -> None:
        self._yaz("paket/a.py", "def bir():\n    pass\n\n\ndef hedef_is():\n    x = 1\n    return x\n")
        satirlar = baglam.paket_satirlari(self.kok, self.kok, ["paket/a.py", "yok.py"], "hedef")
        self.assertEqual(satirlar[0], "indeks: paket/a.py · bir 1-2, hedef_is 5-7")
        self.assertTrue(satirlar[1].startswith("okuma: "))
        self.assertIn("paket/a.py", baglam.paket_satirlari(self.kok, self.kok, [], "hedef")[0])
        self.assertEqual(baglam.paket_satirlari(self.kok, self.kok, ["yok.py"], "hedef"), [])
        self._yaz(".yolharitasi.toml", "")
        self.assertEqual(baglam.paket_satirlari(self.kok, self.kok, ["paket/a.py"], "hedef"), [])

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


class HataBaglamiTest(unittest.TestCase):
    _yaz = BaglamTest._yaz

    def setUp(self) -> None:
        BaglamTest.setUp(self)
        self._yaz("tests/test_fatura.py", "from src.odeme.fatura import fatura_kes\n")
        self._yaz("docs/odeme.md", "# Ödeme\nKesim `src/odeme/fatura.py` içinde.\n")
        self._yaz("harita/kararlar/K-0001 Fatura.md", "fatura.py tek giriş noktasıdır\n")
        self._yaz("docs/ilgisiz.md", "başka konu: yenifatura.py\n")

    def _hata(self, iz: str) -> baglam.HataBaglami:
        return baglam.hata_baglami(self.kok, iz)

    def test_python_izi_modul_dosya_etkilenen_ve_belge(self) -> None:
        yol = self.kok / "src" / "odeme" / "fatura.py"
        s = self._hata(f'Traceback (most recent call last):\n  File "{yol}", line 4, in fatura_kes\nValueError: x')
        self.assertEqual(s.dosyalar, ("src/odeme/fatura.py",))
        metin = s.metin()
        self.assertIn("proje: proje", metin)
        self.assertIn("modül: src/odeme", metin)
        self.assertIn("src/odeme/fatura.py:4 · fatura_kes", metin)
        self.assertIn("tests/test_fatura.py", s.etkilenen)
        self.assertEqual(s.belgeler, ("harita/kararlar/K-0001 Fatura.md:1", "docs/odeme.md:2"))
        self.assertNotIn(GOVDE, metin)

    def test_js_ve_goreli_iz_sondaki_cagri_onde(self) -> None:
        self._yaz("web/a.js", "function bir() {}\n")
        self._yaz("web/b.js", "function iki() {}\n")
        s = self._hata("TypeError: x\n    at iki (web\\b.js:1:5)\n    at bir (./web/a.js:1:3)")
        self.assertEqual(s.dosyalar, ("web/b.js", "web/a.js"))
        s = self._hata('File "src/ortak/para.py", line 2\nFile "src/odeme/fatura.py", line 3')
        self.assertEqual(s.dosyalar, ("src/odeme/fatura.py", "src/ortak/para.py"))

    def test_unittest_adindan_dosya(self) -> None:
        s = self._hata("ERROR: test_x (tests.test_fatura.T.test_x)")
        self.assertEqual(s.dosyalar, ("tests/test_fatura.py",))

    def test_baska_makinenin_mutlak_yolu_sonekle_eslesir(self) -> None:
        s = self._hata('File "/home/ci/is/src/odeme/fatura.py", line 3')
        self.assertEqual(s.dosyalar, ("src/odeme/fatura.py",))

    def test_agac_disi_ve_belirsiz_yol_alinmaz(self) -> None:
        self._yaz("diger/fatura.py", "pass\n")
        self._yaz("json/decoder.py", "pass\n")
        s = self._hata('File "C:/Python/Lib/json/decoder.py", line 3\nfatura.py:1')
        self.assertEqual(s.dosyalar, ())
        self.assertIn("izde projeye ait dosya yok", s.metin())

    def test_bos_iz_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            self._hata("  ")

    def test_cli(self) -> None:
        self._yaz("yol-haritasi/Roadmap.md", "# x\n")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "hata", "src/odeme/fatura.py:3"])
        self.assertEqual(kod, 0, cikti.getvalue())
        self.assertIn("src/odeme/fatura.py:3 · fatura_kes", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
