"""MOT-VRM-3a (R-03): koşu komutları sıradan yolda büyük `reference/kos.md`'yi yüklemez; kurulum yh yolunu ekleyebilir."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import kur_kullanici

KOK = Path(__file__).resolve().parent.parent
KOMUTLAR = ("yh-kos.md", "yh-gece.md")
KOSUL = re.compile(r"\b(DUR|hata)\b")


class KomutYukuTesti(unittest.TestCase):
    def test_kos_md_kosulsuz_izlenmez(self) -> None:
        for ad in KOMUTLAR:
            metin = (KOK / "commands" / ad).read_text(encoding="utf-8")
            self.assertNotRegex(metin, r"kos\.md`?'?y?i izle", ad)
            for paragraf in re.split(r"\n\s*\n|\n(?=- )", metin):  # boş satır ya da madde imi yeni paragraf
                if "kos.md" in paragraf:
                    self.assertRegex(paragraf, KOSUL, f"{ad}: kos.md yalnız DUR / hata dalında anılır: {paragraf[:80]}")

    def test_varsayilan_yol_tek_komutla_tarifli(self) -> None:
        self.assertIn("yh kos devret --kip gece", (KOK / "commands" / "yh-kos.md").read_text(encoding="utf-8"))
        for ad in KOMUTLAR:
            self.assertIn("yh kos devret --kip gece", (KOK / "commands" / ad).read_text(encoding="utf-8"))

    def test_kurulum_yh_yolunu_ekler(self) -> None:
        kurulu = kur_kullanici.beklenen(KOK, "py -3")
        for ad in KOMUTLAR:
            self.assertIn("(komut: `py -3 ", kurulu[f"commands/{ad}"], f"{ad}: kurulu kopya yh yolunu taşımalı")


if __name__ == "__main__":
    unittest.main()
