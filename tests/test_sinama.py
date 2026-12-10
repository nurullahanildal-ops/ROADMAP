import unittest

from yolharitasi.sinama import (
    DURUMLAR,
    SEVIYELER,
    SinamaAyar,
    ayar_oku,
    durum_belirle,
    gecti_mi,
    karar_ver,
    seviye_komutlari,
    seviye_sec,
    sinayici_sec,
)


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


class SinamaSeviyeleri(unittest.TestCase):
    def test_dort_seviye_l0_hep_var(self) -> None:
        self.assertEqual(SEVIYELER, ("L0", "L1", "L2", "L3"))
        for sv in SEVIYELER:
            self.assertEqual(seviye_komutlari(sv, ["t.a"], ["t.b"])[0][:2], ["uvx", "ruff"])

    def test_komut_icerigi(self) -> None:
        self.assertEqual(len(seviye_komutlari("L0")), 2)
        self.assertIn("t.a", seviye_komutlari("L1", ["t.a"], ["t.b"])[-1])
        self.assertIn("t.b", seviye_komutlari("L2", ["t.a"], ["t.b"])[-1])
        self.assertIn("discover", seviye_komutlari("L3")[-1])
        self.assertEqual(len(seviye_komutlari("L1", [])), 2)  # test yok: komut eklenmez
        with self.assertRaises(ValueError):
            seviye_komutlari("L9")

    def test_seviye_sec(self) -> None:
        self.assertEqual(seviye_sec(["notlar/a.md"]), "L0")
        self.assertEqual(seviye_sec(["motor/yolharitasi/kos.py"], 3), "L1")
        self.assertEqual(seviye_sec(["motor/yolharitasi/kos.py"], 8), "L2")
        self.assertEqual(seviye_sec([r"motor\yolharitasi\__init__.py"]), "L2")
        self.assertEqual(seviye_sec([], tam_zorla=True), "L3")


if __name__ == "__main__":
    unittest.main()
