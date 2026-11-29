from __future__ import annotations

import dataclasses
import unittest

from tests.ornek import KasaTesti
from yolharitasi.dogrula import dogrula
from yolharitasi.sira import evre_degeri

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"


class EvreAyariTesti(KasaTesti):
    def test_kategori_evresi_okunur(self) -> None:
        h = self.harita()
        kod = h.not_kategori_kodu(h.madde("be-ses-2").alan)
        h.ayar.kategoriler = [dataclasses.replace(k, evre="son") if k.kod == kod else k for k in h.ayar.kategoriler]
        self.assertEqual(evre_degeri(h, h.madde("be-ses-2")), "son")

    def test_on_bilgi_kategoriyi_gecer(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace("kod: BE-SES\n", "kod: BE-SES\nevre: ana\n"))
        h = self.harita()
        h.ayar.kategoriler = [dataclasses.replace(k, evre="son") for k in h.ayar.kategoriler]
        self.assertEqual(evre_degeri(h, h.madde("be-ses-2")), "ana")

    def test_gecersiz_evre_uyarir(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace("kod: BE-SES\n", "kod: BE-SES\nevre: sonn\n"))
        h = self.harita()
        h.ayar.kategoriler = [dataclasses.replace(k, evre="xx") for k in h.ayar.kategoriler[:1]]
        mesaj = " ".join(str(b) for b in dogrula(h.ayar, h))
        self.assertIn("geçersiz evre: sonn", mesaj)
        self.assertIn("UI: geçersiz evre xx", mesaj)

    def test_dort_evre_gecerli_surekli_okunur(self) -> None:
        h = self.harita()
        evreler = ("temel", "cekirdek", "yuzey", "son", "ana")
        h.ayar.kategoriler = [
            dataclasses.replace(k, evre=e, surekli=(e == "yuzey")) for k, e in zip(h.ayar.kategoriler, evreler, strict=False)
        ]
        mesaj = " ".join(str(b) for b in dogrula(h.ayar, h))
        self.assertNotIn("geçersiz evre", mesaj)
        self.assertTrue(any(k.surekli for k in h.ayar.kategoriler if k.evre == "yuzey"))

    def test_son_evre_surekli_olamaz(self) -> None:
        h = self.harita()
        h.ayar.kategoriler = [dataclasses.replace(h.ayar.kategoriler[0], evre="son", surekli=True)]
        self.assertIn("son evre sürekli olamaz", " ".join(str(b) for b in dogrula(h.ayar, h)))


if __name__ == "__main__":
    unittest.main()
