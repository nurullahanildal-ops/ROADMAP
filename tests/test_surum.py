"""Sürüm düzeni (YAY-HER-1k): sürüm numarası her dosyada aynı, CHANGELOG'da o sürümün başlığı var."""

import json
import re
import tomllib
import unittest
from pathlib import Path

from yolharitasi import BICIM, __version__

KOK = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def _json_surum(yol: str) -> str:
    return str(json.loads((KOK / yol).read_text(encoding="utf-8"))["version"])


class SurumTesti(unittest.TestCase):
    def test_semver(self) -> None:
        self.assertRegex(__version__, SEMVER)

    def test_her_dosyada_ayni_surum(self) -> None:
        pyproject = tomllib.loads((KOK / "pyproject.toml").read_text(encoding="utf-8"))
        surumler = {
            "pyproject.toml": pyproject["project"]["version"],
            ".claude-plugin/plugin.json": _json_surum(".claude-plugin/plugin.json"),
            "eklenti/yh-agac/manifest.json": _json_surum("eklenti/yh-agac/manifest.json"),
            "eklenti/yh-harita/package.json": _json_surum("eklenti/yh-harita/package.json"),
        }
        self.assertEqual({ad: s for ad, s in surumler.items() if s != __version__}, {})

    def test_changelog_surum_basligi(self) -> None:
        metin = (KOK / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [Yayımlanmamış]", metin)
        basliklar = re.findall(r"(?m)^## \[(\d+\.\d+\.\d+)\]", metin)
        self.assertIn(__version__, basliklar)
        self.assertEqual(basliklar[0], __version__, "en yeni sürüm üstte olmalı")
        self.assertEqual(len(basliklar), len(set(basliklar)))

    def test_changelog_bicim_satiri(self) -> None:
        metin = (KOK / "CHANGELOG.md").read_text(encoding="utf-8")
        bolum = metin.split(f"## [{__version__}]", 1)[1].split("\n## ", 1)[0]
        self.assertIn(f"`BICIM = {BICIM}`", bolum)


if __name__ == "__main__":
    unittest.main()
