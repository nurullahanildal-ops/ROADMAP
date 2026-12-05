"""MOT-EKP-8: makine denetimi (git, Python, uv, gh, Claude Code, skill-creator, VS Code, panel) ve onaylı kurulum.
Gerçek program çağrılmaz: `calistir` sahte."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from yolharitasi import ortam


def sahte(eksik: set[str], kayit: list[list[str]] | None = None) -> ortam.Calistir:
    def calistir(komut: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
        if kayit is not None:
            kayit.append(komut)
        anahtar = " ".join(komut[:2])
        if komut[0] in eksik or anahtar in eksik:
            return 127, "yok"
        if anahtar == "git config":
            return 0, "Ad"
        return 0, "sürüm 1.2.3"

    return calistir


class OrtamTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._g = tempfile.TemporaryDirectory()
        self.addCleanup(self._g.cleanup)
        self.hesap = Path(self._g.name) / ".claude-ikinci"
        self.ev = Path(self._g.name) / "ev"
        (self.hesap / "plugins").mkdir(parents=True)

    def eklenti_yaz(self, *adlar: str) -> None:
        (self.hesap / "plugins" / "installed_plugins.json").write_text(
            json.dumps({"version": 2, "plugins": {a: [] for a in adlar}}), encoding="utf-8"
        )
        (self.hesap / "plugins" / "known_marketplaces.json").write_text(json.dumps({ortam.PAZAR: {}}), encoding="utf-8")

    def adlar(self, bulgular: list[ortam.Bulgu]) -> dict[str, bool]:
        return {b.ad: b.tamam for b in bulgular}

    def test_hepsi_var(self) -> None:
        self.eklenti_yaz(ortam.SKILL_CREATOR)
        (self.ev / ".vscode" / "extensions" / "yh.yh-harita-0.1.0").mkdir(parents=True)
        b = ortam.denetle(self.hesap, sahte(set()), self.ev)
        self.assertTrue(all(self.adlar(b).values()), ortam.metin(b))
        self.assertTrue(ortam.metin(b).endswith("ortam tamam"))

    def test_eksik_eklenti_ve_gh_girisi(self) -> None:
        self.eklenti_yaz("baska@pazar")
        b = ortam.denetle(self.hesap, sahte({"gh auth"}), self.ev)
        d = self.adlar(b)
        self.assertFalse(d["skill-creator eklentisi"])
        self.assertFalse(d["GitHub girişi"])
        self.assertFalse(d["yh harita paneli"])
        m = ortam.metin(b)
        self.assertIn("kur: claude plugin install skill-creator@claude-plugins-official", m)
        self.assertIn("elle: gh auth login", m)

    def test_program_yoksa_alt_denetim_yok(self) -> None:
        b = ortam.denetle(self.hesap, sahte({"claude", "gh", "code"}), self.ev)
        d = self.adlar(b)
        self.assertFalse(d["Claude Code"])
        self.assertNotIn("skill-creator eklentisi", d)
        self.assertNotIn("GitHub girişi", d)
        self.assertNotIn("yh harita paneli", d)

    def test_kur_her_eksigi_sorar_hayir_denince_calistirmaz(self) -> None:
        self.eklenti_yaz()
        kayit: list[list[str]] = []
        b = ortam.denetle(self.hesap, sahte(set()), self.ev)
        sorular: list[str] = []
        sonuc = ortam.kur(b, lambda s: sorular.append(s) or False, self.hesap, sahte(set(), kayit), panel=lambda: "x")
        self.assertIn("skill-creator eklentisi: kurulmadı (kişi hayır dedi)", sonuc)
        self.assertEqual(kayit, [])
        self.assertTrue(any("skill-creator" in s for s in sorular))

    def test_kur_eklenti_pazar_yoksa_once_ekler(self) -> None:
        kayit: list[list[str]] = []
        b = ortam.denetle(self.hesap, sahte(set()), self.ev)
        sonuc = ortam.kur(b, lambda s: "skill-creator" in s, self.hesap, sahte(set(), kayit))
        self.assertEqual(
            kayit,
            [
                ["claude", "plugin", "marketplace", "add", ortam.PAZAR_KAYNAK],
                ["claude", "plugin", "install", ortam.SKILL_CREATOR],
            ],
        )
        self.assertIn("skill-creator eklentisi: kuruldu", sonuc)


if __name__ == "__main__":
    unittest.main()
