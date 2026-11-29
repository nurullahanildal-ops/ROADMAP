"""Yarım hat kanonik sırası (MOT-BAS-24): belgedeki sıra == motor zinciri (K-0105, K-0106)."""

import re
import unittest
from pathlib import Path

from yolharitasi import cli, yarim, yarim_hepsi

KOK = Path(__file__).resolve().parent.parent
KOD = re.compile(r"MOT-(?:BAS|SRG)-\d+[a-z]?")


def _kodlar(metin: str) -> list[str]:
    return KOD.findall(metin)


class YarimSiraTest(unittest.TestCase):
    def test_taban_agactan_sonra(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        self.assertLess(kodlar.index("MOT-BAS-2d"), kodlar.index("MOT-BAS-2c"))
        self.assertEqual(len(kodlar), len(set(kodlar)))

    def test_yh_kur_sirasi(self) -> None:
        s = (KOK / "skills/yh-kur/SKILL.md").read_text(encoding="utf-8")
        blok = s[s.index("1. **Keşif**") :]
        self.assertEqual(_kodlar(blok), [k for k, _, _ in yarim.SIRA])

    def test_yh_kur_komutlari(self) -> None:
        """Belgedeki her adımın komutu motordaki komutla aynı ve sırası aynı (MOT-BAS-48)."""
        s = (KOK / "skills/yh-kur/SKILL.md").read_text(encoding="utf-8")
        blok = s[s.index("1. **Keşif**") :]
        belge = re.findall(r"^\s*\d+\. \*\*[^*]+\*\* `([^`]+)`", blok, re.M)
        self.assertEqual(belge, [komut for _, komut, _ in yarim.SIRA])

    def test_sira_komutlari_gercek_komut(self) -> None:
        """Motorun koşacağı her adım gerçek ayrıştırıcıdan geçer: belgedeki komut çalışmayan komut olamaz."""
        ayristirici = cli._ayristirici()
        for _, komut, ad in yarim.SIRA:
            with self.subTest(adim=ad):
                a = ayristirici.parse_args(yarim_hepsi.argv(komut, "X-1", "C:/p"))
                self.assertTrue(a.komut)

    def test_hat_md_sirasi(self) -> None:
        s = (KOK / "skills/yh/reference/hat.md").read_text(encoding="utf-8")
        a = s.index("## Yarım hat sırası (MOT-BAS-24)")
        blok = s[a : s.index("\n## ", a + 5)]
        satirlar = [x for x in blok.splitlines() if x.startswith("| ") and KOD.search(x)]
        self.assertEqual([_kodlar(x)[0] for x in satirlar], [k for k, _, _ in yarim.SIRA])
        for x, (_, komut, _) in zip(satirlar, yarim.SIRA, strict=True):
            self.assertIn(f"`{komut}`", x)

    def test_sonraki_zincir(self) -> None:
        self.assertIn("yh yarim taban", yarim.SONRAKI)
        self.assertIn("yh yarim backend", yarim.sonraki_adim("MOT-BAS-10a"))
        self.assertIn("yh yarim yapi", yarim.sonraki_adim("MOT-BAS-10b"))
        self.assertEqual(yarim.sonraki_adim("MOT-BAS-2h"), "")


if __name__ == "__main__":
    unittest.main()
