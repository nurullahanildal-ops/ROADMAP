"""Ajan çıktısı: gizli değer maskesi ve özette son N dolu satır (EKO-KPT-17a)."""

from __future__ import annotations

import unittest

from yolharitasi import operasyon
from yolharitasi.gizlilik import GIZLI, gizli_maskele


class MaskeTesti(unittest.TestCase):
    def test_desenler_gizlenir(self) -> None:
        for ham in (
            "Authorization: Bearer abcdef1234567890",
            "ghp_" + "a" * 30,
            "sk-" + "b" * 24,
            "AKIA" + "A" * 16,
            "https://kisi:parola123@ornek.org/x",
            "API_TOKEN=degerdeger",
            "password: 'gizli sey'",
            "-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n-----END RSA PRIVATE KEY-----",
        ):
            with self.subTest(ham=ham):
                sonuc = gizli_maskele(ham)
                self.assertIn(GIZLI, sonuc)
                for parca in ("abcdef1234567890", "parola123", "degerdeger", "MIIabc", "gizli sey"):
                    self.assertNotIn(parca, sonuc)

    def test_siradan_metin_degismez(self) -> None:
        for m in ("test geçti: 12 test, 0 başarısız", "commit ede048e1 atıldı", "token sayısı arttı", "https://ornek.org/a"):
            self.assertEqual(gizli_maskele(m), m)


class CiktiTesti(unittest.TestCase):
    def test_son_n_dolu_satir_maskeli(self) -> None:
        ham = ["bir", "", "  ", "iki", "TOKEN=abc123xyz", "dört"]
        self.assertEqual(operasyon.cikti_satirlari(ham, 3), [f"TOKEN={GIZLI}", "dört"][:0] + ["iki", f"TOKEN={GIZLI}", "dört"])

    def test_kayit_yoksa_bos_liste(self) -> None:
        for ham in (None, 5, {}, []):
            self.assertEqual(operasyon.cikti_satirlari(ham), [])

    def test_metin_satirlara_bolunur(self) -> None:
        self.assertEqual(operasyon.cikti_satirlari("a\n\nb\n"), ["a", "b"])

    def test_ajan_ozeti_cikti_tasir(self) -> None:
        y = {"kod": "X-1", "yuva": 1, "cikti": ["ok", "Bearer abcdefgh12345"]}
        a = operasyon._ajan(y, None, 100.0, lambda p: True, set())
        self.assertEqual(a["cikti"], ["ok", f"Bearer {GIZLI}"])
        self.assertEqual(operasyon._ajan({"kod": "X-2"}, None, 100.0, lambda p: True, set())["cikti"], [])

    def test_es_cikti_yeniden_suzulur(self) -> None:
        e = {"makine": "m", "acik": True, "zaman": "", "op": {"ajanlar": [{"kod": "A-1", "cikti": ["password=hunter2x"]}]}}
        g = operasyon.es(e, 100.0, 100.0)
        self.assertEqual(g["ajanlar"][0]["cikti"], [f"password={GIZLI}"])


if __name__ == "__main__":
    unittest.main()
