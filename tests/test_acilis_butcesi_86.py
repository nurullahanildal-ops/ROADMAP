"""MOT-BAS-86: plan dosyası şişmesin; açılışta okunan dosyalar ≤ 25 KB (TASARIM §17), sıradaki iş tek yerde."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ACILIS = ["CLAUDE.md", "yol-haritasi/SIMDI.md", "yol-haritasi/hafiza/00_INDEX.md"]
BUTCE = 25 * 1024


class AcilisButcesiTesti(unittest.TestCase):
    def test_acilis_dosyalari_butceyi_asmaz(self) -> None:
        toplam = sum((KOK / d).stat().st_size for d in ACILIS if (KOK / d).exists())
        self.assertLessEqual(toplam, BUTCE, f"açılış dosyaları {toplam} bayt; bütçe {BUTCE}")

    def test_siradaki_is_tek_bolum(self) -> None:
        s = KOK / "yol-haritasi" / "SIMDI.md"
        if not s.exists():
            self.skipTest("SIMDI.md yok")
        baslik = re.findall(r"^#+\s*sıradaki", s.read_text(encoding="utf-8"), re.I | re.M)
        self.assertLessEqual(len(baslik), 1, "sıradaki iş birden çok bölümde")


if __name__ == "__main__":
    unittest.main()
