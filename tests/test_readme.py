"""README TR / EN (YAY-HER-1g): iki dil aynı komutları anlatır, eskimiş komut ve tek platform başlatıcı yok."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
README = {"tr": KOK / "README.md", "en": KOK / "README.en.md"}


def _komutlar_tablosu(metin: str) -> set[str]:
    """Kısa yollar tablosundaki eğik çizgili komut adları (`/yh-kos` → yh-kos)."""
    return set(re.findall(r"^\| `/([a-z-]+)", metin, re.MULTILINE))


class ReadmeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.metin = {dil: yol.read_text(encoding="utf-8") for dil, yol in README.items()}

    def test_iki_dil_var_ve_birbirine_bagli(self) -> None:
        self.assertIn("(README.en.md)", self.metin["tr"])
        self.assertIn("(README.md)", self.metin["en"])

    def test_her_slash_komutu_iki_dilde_de_var(self) -> None:
        komutlar = {p.stem for p in (KOK / "commands").glob("*.md")}
        for dil, metin in self.metin.items():
            self.assertEqual(_komutlar_tablosu(metin), komutlar, dil)

    def test_skill_ve_lisans(self) -> None:
        for dil, metin in self.metin.items():
            self.assertIn("`yh-kur`", metin, dil)
            self.assertIn("MIT", metin, dil)
            self.assertIn("(LICENSE)", metin, dil)
        self.assertTrue((KOK / "LICENSE").is_file())
        self.assertTrue((KOK / "skills" / "yh-kur").is_dir())

    def test_kurulum_cok_platform(self) -> None:
        for dil, metin in self.metin.items():
            self.assertNotIn("py -3.12", metin, dil)
            self.assertIn('python3 "$HOME/.yol-haritasi/kur.py"', metin, dil)
            self.assertIn('py -3 "$HOME/.yol-haritasi/kur.py"', metin, dil)
            self.assertIn("--guncelle", metin, dil)
            self.assertIn("/plugin install yh@yol-haritasi", metin, dil)

    def test_eklenti_adlari_readme_ile_uyumlu(self) -> None:
        plugin = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        pazar = json.loads((KOK / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        komut = f"/plugin install {plugin['name']}@{pazar['name']}"
        self.assertIn(plugin["name"], [e["name"] for e in pazar["plugins"]])
        for dil, metin in self.metin.items():
            self.assertIn(komut, metin, dil)

    def test_motor_komutlari_gercek(self) -> None:
        import argparse

        from yolharitasi import cli

        p = cli._ayristirici()
        alt = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
        gercek = set(alt.choices)
        for dil, metin in self.metin.items():
            adlar = re.findall(r"`yh ([a-z_-]+)", metin)
            self.assertGreaterEqual(len(adlar), 10, dil)
            for ad in adlar:
                self.assertIn(ad, gercek, f"{dil}: yh {ad}")


if __name__ == "__main__":
    unittest.main()
