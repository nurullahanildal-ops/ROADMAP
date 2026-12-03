"""MOT-KOS-94: korunan rehberler işçiye tam takımı koşturmaz; paketteki etkilenen test satırını gösterir."""

import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def _oku(yol: str) -> str:
    return re.sub(r"\s+", " ", (KOK / yol).read_text(encoding="utf-8"))


class BelgeTestKurali(unittest.TestCase):
    def test_mot_kos_skill_tam_kosu_istemez(self) -> None:
        yol = KOK / ".claude/skills/mot-kos/SKILL.md"
        if not yol.exists():
            self.skipTest("mot-kos skill'i yok")
        metin = _oku(".claude/skills/mot-kos/SKILL.md")
        self.assertNotIn("sonra tam koşu", metin)
        self.assertNotIn("discover -s tests", metin)
        self.assertIn("paketteki `test` satırı", metin)
        self.assertIn("Tam takımı işçi koşmaz", metin)

    def test_isci_paketteki_test_satiri(self) -> None:
        metin = _oku(".claude/agents/yh-isci.md")
        self.assertNotIn("(paketteki `komutlar:`)", metin)
        self.assertIn("paketteki `test` satırı", metin)
        self.assertIn("tam takımı koşma", metin)


if __name__ == "__main__":
    unittest.main()
