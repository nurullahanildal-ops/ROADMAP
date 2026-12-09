import unittest

from yolharitasi.sinama import DURUMLAR, SinamaAyar, ayar_oku, durum_belirle, gecti_mi, karar_ver, sinayici_sec


class SinamaPolitikasi(unittest.TestCase):
    def test_varsayilan(self) -> None:
        self.assertEqual(ayar_oku({}), SinamaAyar("bosta", 0.7))

    def test_makine_ozel_ezer(self) -> None:
        ham = {"sinama": {"politika": "bosta", "yuk_esik": 0.5,
                          "makine": {"laptop": {"politika": "hayir"}}}}
        self.assertEqual(ayar_oku(ham, "laptop").politika, "hayir")
        self.assertEqual(ayar_oku(ham, "masaustu"), SinamaAyar("bosta", 0.5))

    def test_gecersiz_hata(self) -> None:
        with self.assertRaises(ValueError):
            ayar_oku({"sinama": {"politika": "belki"}})
        for esik in (0, 1.5, True, "x"):
            with self.assertRaises(ValueError):
                ayar_oku({"sinama": {"yuk_esik": esik}})

    def test_kararlar(self) -> None:
        self.assertFalse(karar_ver(SinamaAyar("hayir"), 0.0).sina)
        self.assertTrue(karar_ver(SinamaAyar("once"), 0.99).sina)
        self.assertTrue(karar_ver(SinamaAyar("bosta", 0.7), 0.69).sina)
        self.assertFalse(karar_ver(SinamaAyar("bosta", 0.7), 0.7).sina)
        self.assertFalse(karar_ver(SinamaAyar("bosta"), None).sina)

    def test_sinayici_sec_sirasi(self) -> None:
        m = {
            "a": (SinamaAyar("bosta", 0.7), 0.5),
            "b": (SinamaAyar("once"), 0.95),
            "c": (SinamaAyar("bosta", 0.7), 0.2),
            "d": (SinamaAyar("hayir"), 0.0),
            "e": (SinamaAyar("bosta", 0.7), 0.9),
        }
        self.assertEqual(sinayici_sec(m), ["b", "c", "a"])


class SinamaDurumu(unittest.TestCase):
    def test_bes_durum(self) -> None:
        self.assertEqual(len(DURUMLAR), 5)
        self.assertEqual(durum_belirle(3, gecen=3), "gecti")
        self.assertEqual(durum_belirle(3, gecen=2, kalan=1), "kaldi")
        self.assertEqual(durum_belirle(3, hata=True), "hata")
        self.assertEqual(durum_belirle(3, atlandi=True), "atlandi")

    def test_sifir_secim_gecmez(self) -> None:
        d = durum_belirle(0)
        self.assertEqual(d, "secilmedi")
        self.assertFalse(gecti_mi(d))

    def test_yalniz_gecti_gecer(self) -> None:
        self.assertTrue(gecti_mi("gecti"))
        for d in ("kaldi", "hata", "atlandi", "secilmedi"):
            self.assertFalse(gecti_mi(d))
        with self.assertRaises(ValueError):
            gecti_mi("x")


if __name__ == "__main__":
    unittest.main()
