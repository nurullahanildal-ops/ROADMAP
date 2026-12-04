"""MOT-KOS-103c: madde testi uzakta (`gerek::` ve `[kos] uzak_komut` kalıbı); sahte makine, gerçek ağ yok."""

import unittest
from unittest import mock

from yolharitasi import kos, uzak
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

GPU = Makine(ad="gpu1", ssh="k@a", kok="D:/p", cikti="D:/c", yetenek=("gpu", "blender"))
DUZ = Makine(ad="duz", ssh="k@b", kok="D:/p", cikti="D:/c")
TUM = {"duz": DUZ, "gpu1": GPU}
KOMUT = "py -3.12 -m unittest tests.test_a"


class Secim(unittest.TestCase):
    def test_gerek_yetenegi_tasiyan_makine(self):
        self.assertIs(uzak.test_makinesi({}, {"gerek": ["gpu"]}, KOMUT, TUM), GPU)

    def test_gerek_birden_cok_hepsi_gerekir(self):
        self.assertIs(uzak.test_makinesi({}, {"gerek": ["gpu, Blender"]}, KOMUT, TUM), GPU)
        self.assertIsNone(uzak.test_makinesi({}, {"gerek": ["gpu, cuda"]}, KOMUT, TUM))

    def test_gerek_varsa_kalip_bakilmaz(self):
        ham = {"kos": {"uzak_komut": ["unittest"]}}
        self.assertIsNone(uzak.test_makinesi(ham, {"gerek": ["cuda"]}, KOMUT, TUM))

    def test_kalip_ilk_makine_ya_da_secilen(self):
        ham = {"kos": {"uzak_komut": ["unittest"]}}
        self.assertIs(uzak.test_makinesi(ham, {}, KOMUT, TUM), DUZ)
        ham["kos"]["uzak_makine"] = "gpu1"
        self.assertIs(uzak.test_makinesi(ham, {}, KOMUT, TUM), GPU)

    def test_kalip_tutmazsa_yerel(self):
        ham = {"kos": {"uzak_komut": ["blender"]}}
        self.assertIsNone(uzak.test_makinesi(ham, {}, KOMUT, TUM))

    def test_makine_yoksa_ya_da_ayar_yoksa_yerel(self):
        self.assertIsNone(uzak.test_makinesi({}, {"gerek": ["gpu"]}, KOMUT, {}))
        self.assertIsNone(uzak.test_makinesi({}, {}, KOMUT, TUM))

    def test_gecersiz_kalip_anlasilir_hata(self):
        with self.assertRaises(YhHata):
            uzak.test_makinesi({"kos": {"uzak_komut": ["("]}}, {}, KOMUT, TUM)


class Satir(unittest.TestCase):
    def test_satir_yh_uzak_komutu(self):
        s = uzak.test_satiri(GPU, KOMUT)
        self.assertIn(f"yh uzak gpu1 -- {KOMUT}", s)
        self.assertIn("commit'lenmiş HEAD", s)

    def test_cok_uzun_ya_da_bos_komut_satir_vermez(self):
        self.assertIsNone(uzak.test_satiri(GPU, ""))
        self.assertIsNone(uzak.test_satiri(GPU, "x" * 1001))


class PaketEki(unittest.TestCase):
    def _ayar(self, ham):
        a = mock.Mock()
        a.ham = ham
        return a

    def test_makine_kapaliyken_ek_yok(self):
        m = mock.Mock(alanlar={"gerek": ["gpu"]})
        with mock.patch.object(kos, "secili_komut", return_value=KOMUT):
            self.assertEqual(kos._uzak_test_eki(self._ayar({}), m, ["tests/test_a.py"], KOMUT), "")

    def test_gerek_olan_madde_uzak_satiri_alir(self):
        m = mock.Mock(alanlar={"gerek": ["gpu"]})
        with (
            mock.patch("yolharitasi.makine.yukle", return_value=TUM),
            mock.patch.object(kos, "secili_komut", return_value=KOMUT),
        ):
            ek = kos._uzak_test_eki(self._ayar({"kos": {"makineler": ["*"]}}), m, ["tests/test_a.py"], KOMUT)
        self.assertTrue(ek.startswith("\nuzak test (gpu1): yh uzak gpu1 -- "))

    def test_ayar_hatasi_eki_sessizce_atlar(self):
        m = mock.Mock(alanlar={})
        with mock.patch("yolharitasi.makine.yukle", side_effect=YhHata("bozuk")):
            self.assertEqual(kos._uzak_test_eki(self._ayar({}), m, ["t"], KOMUT), "")


if __name__ == "__main__":
    unittest.main()
