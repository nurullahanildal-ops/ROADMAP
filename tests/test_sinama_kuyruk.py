import unittest

from yolharitasi.sinama import SinamaKuyrugu


class KuyrukTesti(unittest.TestCase):
    def test_ayni_sha_iki_kez_eklenmez(self):
        k = SinamaKuyrugu()
        self.assertTrue(k.ekle("a1"))
        self.assertFalse(k.ekle("a1"))

    def test_iki_makine_ayni_sha_almaz(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        self.assertEqual(k.al("m1"), "a1")
        self.assertIsNone(k.al("m2"))

    def test_eski_sha_bayat(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.ekle("b2")
        self.assertEqual(k.durum("a1"), "bayat")
        self.assertEqual(k.al("m1"), "b2")
        self.assertIsNone(k.al("m2"))

    def test_alinan_eski_sha_bayatlamaz_ama_birakilinca_bayat(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        k.ekle("b2")
        self.assertEqual(k.durum("a1"), "alindi")
        self.assertTrue(k.birak("a1", "m1"))
        self.assertEqual(k.durum("a1"), "bayat")

    def test_en_yeni_birakilinca_tekrar_bekler(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        k.birak("a1", "m1")
        self.assertEqual(k.al("m2"), "a1")

    def test_bitir_yanlis_makine(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.al("m1")
        with self.assertRaises(ValueError):
            k.bitir("a1", "m2")
        k.bitir("a1", "m1")
        self.assertEqual(k.durum("a1"), "bitti")
        with self.assertRaises(KeyError):
            k.bitir("yok", "m1")

    def test_dict_gidis_donus(self):
        k = SinamaKuyrugu()
        k.ekle("a1")
        k.ekle("b2")
        k.al("m1")
        k2 = SinamaKuyrugu.dict_ten(k.dict_e())
        self.assertEqual(k2.dict_e(), k.dict_e())
        with self.assertRaises(ValueError):
            SinamaKuyrugu.dict_ten({"x": {"durum": "garip"}})

    def test_bos_sha(self):
        with self.assertRaises(ValueError):
            SinamaKuyrugu().ekle("")


if __name__ == "__main__":
    unittest.main()
