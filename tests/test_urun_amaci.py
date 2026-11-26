"""Ürün amacı bekçisi (YAY-HER-2a, F-0004 kabul): `.yolharitasi.toml` [proje] amac cümleleri
00 Proje Tanıtımı, TASARIM §0 ve README taslağında aynen geçer."""

import re
import tomllib
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

# Kişinin amaç cümlelerindeki konular (F-0004); amaç bunları taşımalı.
KONULAR = [
    "yeni bir projeye",
    "yarım projede",
    "Doğru planı",
    "doğru analizi",
    "doğru soruyu",
    "Dosyaları düzenler",
    "ana haritasını",
    "kişi uyurken",
    "ayrıntılı plan",
    "benzerlerini bularak",
    "token tasarrufu",
    "araştırma yaparak fikri",
]


def _duz(metin: str) -> str:
    return re.sub(r"\s+", " ", metin)


class UrunAmaciTest(unittest.TestCase):
    def setUp(self) -> None:
        with (KOK / ".yolharitasi.toml").open("rb") as f:
            self.amac = _duz(str(tomllib.load(f)["proje"].get("amac", ""))).strip()

    def test_amac_konulari(self) -> None:
        self.assertTrue(self.amac, "[proje] amac boş")
        for k in KONULAR:
            self.assertIn(k, self.amac)

    def test_uc_yerde_ayni(self) -> None:
        tasarim = (KOK / "docs" / "TASARIM.md").read_text(encoding="utf-8")
        bolum0 = tasarim.split("## 0.", 1)[1].split("\n## 1.", 1)[0]
        readme = (KOK / "docs" / "YAYIN-METNI.md").read_text(encoding="utf-8")
        readme_giris = readme.split("## README girişi", 1)[1]
        tanitim = (KOK / "yol-haritasi" / "00 Proje Tanıtımı.md").read_text(encoding="utf-8")
        for ad, metin in [("TASARIM §0", bolum0), ("README taslağı", readme_giris), ("00 Proje Tanıtımı", tanitim)]:
            with self.subTest(yer=ad):
                self.assertIn(self.amac, _duz(metin))


if __name__ == "__main__":
    unittest.main()
