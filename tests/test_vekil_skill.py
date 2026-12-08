"""MOT-BEY-14a: skill, komut ve alt ajan sözleşmesi vekil kuralını taşır (F-0084)."""

from __future__ import annotations

import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def oku(yol: str) -> str:
    return (KOK / yol).read_text(encoding="utf-8")


class VekilSkillTesti(unittest.TestCase):
    def test_skill_soru_aracindan_once_vekil(self) -> None:
        self.assertIn("(AskUserQuestion dahil) önce vekil gibi düşün", oku("skills/yh/SKILL.md"))
        beyin = oku("skills/yh/reference/beyin.md")
        for parca in ("[vekil] acik = true", "İç soru", "Kritik soru", "Düz dil", "**SOR**"):
            self.assertIn(parca, beyin)

    def test_komutlar_ve_sozlesme(self) -> None:
        for ad in ("commands/yh-fikir.md", "commands/yh-kos.md"):
            self.assertIn("vekil açıksa", oku(ad), ad)
        self.assertIn("yalnız `SOR` gelirse dur", oku("skills/yh/reference/kos.md"))


if __name__ == "__main__":
    unittest.main()
