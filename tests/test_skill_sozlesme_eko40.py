"""EKO-KSF-40: skill talimatı paket sözleşmesini tekrarlamamalı, çelişmemeli.

Ders: SKILL.md işçiye tam takımı koş diyordu, paket ise işçi koşmaz diyor; skill'li işler 2 kat token harcadı.
"""

import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SKILLER = sorted((KOK / ".claude" / "skills").glob("*/SKILL.md"))
SOZLESME = KOK / ".claude" / "agents" / "yh-isci.md"

# Emir / gereklilik biçimleri; "koşmaz" ve "sürücü koşar" eşleşmez.
EMIR = r"(?:koş|çalıştır|koşulur|koşulmalı|koşmalısın|çalıştırılır|çalıştırılmalı)(?!\w)"
CELISKI = re.compile(rf"(?:tam takım|bütün test|tüm test)[^.;:]*?(?<!\w){EMIR}|unittest\s+discover", re.IGNORECASE)
KOPYA_EN_AZ = 60  # bundan kısa ortak satır (komut, başlık) tekrar sayılmaz


def celiskiler(metin: str) -> list[str]:
    """İşçiye tam takımı koşturan cümleler (satır kaydırması birleştirilir)."""
    bloklar = re.split(r"\n\s*\n|\n(?=\s*(?:[-*#|]|\d+\.|```))", metin)
    return [m.group(0) for b in bloklar for m in CELISKI.finditer(" ".join(b.split()))]


def _satirlar(metin: str) -> set[str]:
    duz = (re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", s).strip() for s in metin.splitlines())
    return {s for s in duz if len(s) >= KOPYA_EN_AZ}


def tekrarlar(skill: str, sozlesme: str) -> list[str]:
    """Sözleşmeden aynen kopyalanmış uzun satırlar."""
    return sorted(_satirlar(skill) & _satirlar(sozlesme))


class SkillSozlesmeTesti(unittest.TestCase):
    def test_skill_tam_takimi_isciye_kosturmaz(self) -> None:
        self.assertTrue(SKILLER)
        for yol in SKILLER:
            with self.subTest(skill=yol.parent.name):
                self.assertEqual(celiskiler(yol.read_text(encoding="utf-8")), [])

    def test_skill_sozlesme_satirini_kopyalamaz(self) -> None:
        sozlesme = SOZLESME.read_text(encoding="utf-8")
        for yol in SKILLER:
            with self.subTest(skill=yol.parent.name):
                self.assertEqual(tekrarlar(yol.read_text(encoding="utf-8"), sozlesme), [])


class DenetimYakalarTesti(unittest.TestCase):
    def test_celiski_yakalanir(self) -> None:
        for metin in (
            "- Sonunda tam takımı mutlaka koş.",
            "Kapanmadan önce tam takım\n  yeşil olana dek çalıştır.",
            "Bütün testleri koş",
            "```\npy -3.12 -m unittest discover -s tests -t .\n```",
        ):
            with self.subTest(metin=metin):
                self.assertTrue(celiskiler(metin))

    def test_uyumlu_metin_gecer(self) -> None:
        for metin in (
            "Tam takımı işçi koşmaz; sürücü ayrı kopyada koşar.",
            "- Tam takımı koşuda sürücü koşar. `uvx ruff check .` temiz olmalı.",
            "Canlı depoyu klonlayan test `git switch -C main` yapar: tam takım ayrık HEAD'de koşar.",
        ):
            with self.subTest(metin=metin):
                self.assertEqual(celiskiler(metin), [])

    def test_kopya_satir_yakalanir(self) -> None:
        satir = "Yasak: commit, push, ağ, paket kurulumu, korunan yollar, maddenin dosyaları dışına yazma."
        self.assertEqual(tekrarlar(f"# s\n\n- {satir}\n", f"- {satir}\n"), [satir])


if __name__ == "__main__":
    unittest.main()
