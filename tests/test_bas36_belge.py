"""MOT-BAS-36d: toplama sıra eşlemesi, keşif Git satırı ve kurulum özeti belgelerde motorla aynı yerde anlatılır."""

from __future__ import annotations

import unittest
from pathlib import Path

from yolharitasi import yarim

KOK = Path(__file__).resolve().parents[1]


def oku(yol: str) -> str:
    return (KOK / yol).read_text(encoding="utf-8")


def bolum(s: str, bas: str, son: str) -> str:
    i = s.index(bas)
    return s[i : s.index(son, i + len(bas))]


class Bas36Belge(unittest.TestCase):
    def test_sira_toplama_bosluk_ile_ayiklama_arasinda(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        i = kodlar.index("MOT-BAS-36a")
        self.assertEqual(kodlar[i - 1], "MOT-BAS-2e")
        self.assertEqual(kodlar[i + 1], "MOT-BAS-2f")

    def test_hat_md_toplama_bolumu_ve_tablo(self) -> None:
        s = oku("skills/yh/reference/hat.md")
        komut = dict((k, c) for k, c, _ in yarim.SIRA)["MOT-BAS-36a"]
        self.assertIn(f"| MOT-BAS-36a | `{komut}` |", s)
        self.assertIn("## Dağınık işi toplama (MOT-BAS-36a)", s)
        self.assertIn("Aynı dal iki kez sorulmaz", s)

    def test_yh_kur_toplama_git_ozet(self) -> None:
        s = oku("skills/yh-kur/SKILL.md")
        for parca in ("**Toplama** `yh yarim topla", "**Git** satırı", "**Kurulum düğmeleri**", "MOT-BAS-36b", "MOT-BAS-36c"):
            self.assertIn(parca, s)
        self.assertLess(s.index("**Toplama**"), s.index("**Ayıklama**"))

    def test_tasarim_22_guncel(self) -> None:
        s = bolum(oku("docs/TASARIM.md"), "## 22. ", "## 23. ")
        for parca in ("**Git** satırı", "**Kurulum düğmeleri**", "MOT-BAS-36a", "MOT-BAS-36b", "MOT-BAS-36c", "bir kez"):
            self.assertIn(parca, s)
        self.assertNotIn("MOT-BAS-36, henüz yok", s)


if __name__ == "__main__":
    unittest.main()
