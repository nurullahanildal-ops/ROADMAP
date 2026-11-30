import unittest

from yolharitasi import sorgu_uygula as su


def _b(ozet: str, kanit: str, gecis: str = "B", onem: str = "ORTA") -> dict:
    return {"gecis": gecis, "onem": onem, "mercek": "kod", "ozet": ozet, "kanit": kanit}


class AyniKonuTek(unittest.TestCase):
    def test_ayni_dosya_satir_ve_gecis_tek_soru(self) -> None:
        bul = [
            _b("BE-SES-2 test edilemez kabul uygun", "a/b.py:10"),
            _b("BE-SES-2 kabul test edilemez: uygun", "a/b.py:10", gecis="E"),
        ]
        self.assertEqual(len(su.sorular(bul)), 1)

    def test_farkli_satir_ya_da_gecis_ayri_soru(self) -> None:
        bul = [
            _b("BE-SES-2 kabul zayıf", "a/b.py:10"),
            _b("BE-SES-2 kabul zayıf", "a/b.py:11"),
            _b("BE-SES-3 kabul zayıf", "a/b.py:10"),
        ]
        self.assertEqual(len(su.sorular(bul)), 3)

    def test_satirsiz_kanit_birlesmez(self) -> None:
        bul = [_b("BE-SES-2 kabul zayıf", "a/b.py"), _b("BE-SES-2 kabul zayıf", "a/b.py")]
        self.assertEqual(len(su.sorular(bul)), 2)


if __name__ == "__main__":
    unittest.main()
