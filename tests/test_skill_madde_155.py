"""MOT-BAS-155: skill çözüm maddesi işçiye gitmez (`.claude` korunan yol); kurulu skill yeniden yazdırılmaz."""

from __future__ import annotations

import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import kos, olay, olcum


class SkillMaddesi(unittest.TestCase):
    def test_baslik_tanima(self) -> None:
        self.assertEqual(olcum.skill_maddesi("Çözüm: Skill önerisi: «mot-prj» iş türü tekrarlıyor"), ("önerisi", "mot-prj"))
        self.assertEqual(olcum.skill_maddesi("Çözüm: Skill sağlığı: «x» eşik aştı"), ("sağlığı", "x"))
        self.assertIsNone(olcum.skill_maddesi("Önlem: Skill önerisi maddesi .claude yazımında kişiye bağlı"))


class SkillPaketi(KasaTesti):
    def _madde(self) -> str:
        for i in range(1, 1 + olcum.URETIM_EN_AZ):
            olay.yaz(self.ayar.durum_dizini, "kos_kaydet", id=f"be-ses-{i}", sonuc="tamam", skill=[])
        olcum.uretim_oner(self.ayar)
        (s,) = [s for s in self.harita().sorunlar.values() if s.tur == "skill"]
        return str(s.cozum)

    def _paket(self, kimlik: str) -> str:
        h = self.harita()
        return kos.paket(self.ayar, h, h.madde(kimlik))

    def _git(self, *arg: str) -> None:
        kimlik = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(["git", "-C", str(self.ayar.kok), *kimlik, *arg], check=True, capture_output=True)

    def test_oneri_maddesi_ana_oturumda_ve_kopyalama_komutu_yok(self) -> None:
        kimlik = self._madde()
        m = self.harita().madde(kimlik)
        self.assertTrue(kos.ana_oturum_gerekir(self.ayar, m))
        metin = self._paket(kimlik)
        self.assertIn(kos.ANA_OTURUM, metin)
        self.assertIn("skill yazımı: .claude/skills/be-ses/SKILL.md", metin)
        self.assertIn("ana oturum doğrudan yazar", metin)
        self.assertIn("kopyalama komutu verme", metin)
        self.assertNotIn("PowerShell", metin)
        self.assertNotIn("kopyala_komutu", metin)

    def test_kurulu_skill_yeniden_yazdirilmaz(self) -> None:
        kimlik = self._madde()
        yol = self.ayar.kok / ".claude" / "skills" / "be-ses" / "SKILL.md"
        yol.parent.mkdir(parents=True)
        yol.write_text("---\nname: be-ses\n---\n", encoding="utf-8")
        if not (self.ayar.kok / ".git").exists():
            self._git("init", "-q")
        self.assertIn("(commit'siz) · yeniden yazma", self._paket(kimlik))
        self._git("add", "-f", ".claude/skills/be-ses/SKILL.md")
        self._git("commit", "-q", "-m", "skill")
        self.assertIn("(commit'li) · yeniden yazma", self._paket(kimlik))


if __name__ == "__main__":
    unittest.main()
