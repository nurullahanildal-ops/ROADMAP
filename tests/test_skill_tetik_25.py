"""EKO-KSF-25 (ders: Skill açıklaması paket kodu üzerinden tetiklenmeli): skill yazım paketi bu kuralı taşır."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import olcum


class SkillTetikKurali(KasaTesti):
    def test_yazim_satiri_paket_kodu_kuralini_tasir(self) -> None:
        for baslik in ("Çözüm: Skill sağlığı: «mot-bey» eşik aştı", "Çözüm: Skill önerisi: «mot-bey» iş türü"):
            satir = olcum.skill_paket_satiri(self.ayar, baslik)
            self.assertIn("yalnız paket kodu kalıbıyla tetikler (`MOT-BEY-`)", satir, baslik)
            self.assertIn("modül / dosya adı tetik yazılmaz", satir, baslik)


if __name__ == "__main__":
    unittest.main()
