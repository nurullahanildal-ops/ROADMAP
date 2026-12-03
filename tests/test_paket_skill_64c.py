"""MOT-KOS-64c: işçi paketinin `skill:` satırı (uyan skill adı ya da `skill: yok · hat skill öner`)."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import hat


class PaketSkill(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        d = self.ayar.kok / ".claude" / "skills" / "ses-motoru"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            "---\nname: ses-motoru\ndescription: Ses kaydı dönüştürme ve transkripsiyon işleri\n---\n", encoding="utf-8"
        )

    def test_uyan_madde_skill_adini_alir(self) -> None:
        self.assertEqual(
            hat.paket_skill_satiri(self.ayar, "Ses kaydı dönüştürme adımı", ["motor/ses.py"]),
            "skill: ses-motoru · önce oku: .claude/skills/ses-motoru/SKILL.md",  # MOT-BAS-119: işçi dosyayı okur
        )

    def test_uymayan_madde_hat_onerir(self) -> None:
        self.assertEqual(hat.paket_skill_satiri(self.ayar, "Fatura tablosu biçimi", ["x/fatura.py"]), hat.SKILL_YOK)
        self.assertEqual(hat.SKILL_YOK, "skill: yok · hat skill öner")


if __name__ == "__main__":
    unittest.main()
