"""Codex, Gemini (Antigravity + Gemini CLI) ve OpenCode için `kur_kullanici` komut/skill kurulum testleri."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import kur_kullanici  # noqa: E402

BEKLENEN_AKISLAR = ("yh", "yh-kos", "yh-kur", "yh-fikir", "yh-soru", "yh-sorgula", "yh-yapilanlar", "yh-ikinci")
YASAK_CLAUDE = ("EnterPlanMode", "ExitPlanMode", "AskUserQuestion", "model: sonnet", "<ROADMAP>")


class SaglayiciKurulumTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.ev = Path(self._t.name)

    def test_codex_kur_guncelle_kaldir(self) -> None:
        kok = self.ev / ".codex"
        (kok / "skills" / "benim").mkdir(parents=True)
        (kok / "skills" / "benim" / "SKILL.md").write_text("kullanıcı skilli\n", encoding="utf-8")
        (kok / "config.toml").write_text('model = "gpt-6"\n', encoding="utf-8")

        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kur("codex", KOK, kok=kok, py="py -3")

        self.assertEqual(kur_kullanici.saglayici_durum("codex", KOK, kok=kok, py="py -3"), ([], [], []))
        for akis in BEKLENEN_AKISLAR:
            sk = kok / "skills" / akis / "SKILL.md"
            pr = kok / "prompts" / f"{akis}.md"
            self.assertTrue(sk.is_file(), f"eksik codex skill: {sk}")
            self.assertTrue(pr.is_file(), f"eksik codex prompt: {pr}")
            sk_metin = sk.read_text(encoding="utf-8")
            pr_metin = pr.read_text(encoding="utf-8")
            self.assertIn(f"name: {akis}\n", sk_metin)
            self.assertIn("description:", sk_metin)
            self.assertIn("$ARGUMENTS", pr_metin)
            self.assertIn(f"{KOK.as_posix()}/yh.py", sk_metin)
            for yasak in YASAK_CLAUDE:
                self.assertNotIn(yasak, sk_metin)
                self.assertNotIn(yasak, pr_metin)
        self.assertTrue((kok / "skills" / "yh" / "reference" / "saglayicilar.md").is_file())
        self.assertTrue((kok / "agents" / "yh-denetci.md").is_file())
        self.assertTrue((kok / "agents" / "yh-kademeler.md").is_file())

        # Eski dosyayı algılar ve --guncelle mantığıyla yeniler
        (kok / "prompts" / "yh.md").write_text("eski\n", encoding="utf-8")
        _, eski, _ = kur_kullanici.saglayici_durum("codex", KOK, kok=kok, py="py -3")
        self.assertEqual(eski, [kok / "prompts" / "yh.md"])
        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kur("codex", KOK, kok=kok, sor=kur_kullanici._guncelle_sor, py="py -3")
        self.assertEqual(kur_kullanici.saglayici_durum("codex", KOK, kok=kok, py="py -3"), ([], [], []))

        # Kaldırma yalnız yh dosyalarını siler
        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kaldir("codex", KOK, kok=kok)
        self.assertFalse((kok / "prompts" / "yh.md").exists())
        self.assertFalse((kok / "skills" / "yh").exists())
        self.assertTrue((kok / "skills" / "benim" / "SKILL.md").is_file())
        self.assertTrue((kok / "config.toml").is_file())

    def test_gemini_toml_ve_antigravity_skilleri(self) -> None:
        kok = self.ev / ".gemini"
        (kok / "config" / "skills" / "mevcut").mkdir(parents=True)
        (kok / "config" / "skills" / "mevcut" / "SKILL.md").write_text("var olan\n", encoding="utf-8")

        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kur("gemini", KOK, kok=kok, py="py -3")

        self.assertEqual(kur_kullanici.saglayici_durum("gemini", KOK, kok=kok, py="py -3"), ([], [], []))
        for akis in BEKLENEN_AKISLAR:
            toml_yol = kok / "commands" / f"{akis}.toml"
            self.assertTrue(toml_yol.is_file(), f"eksik gemini toml: {toml_yol}")
            veri = tomllib.loads(toml_yol.read_text(encoding="utf-8"))
            self.assertTrue(veri["description"])
            self.assertIn("{{args}}", veri["prompt"])
            self.assertIn(f"{KOK.as_posix()}/yh.py", veri["prompt"])
            for yasak in YASAK_CLAUDE:
                self.assertNotIn(yasak, veri["prompt"])

            for alt in ("skills", "config/skills"):
                sk = kok / alt / akis / "SKILL.md"
                self.assertTrue(sk.is_file(), f"eksik gemini skill: {sk}")
                metin = sk.read_text(encoding="utf-8")
                self.assertIn(f"name: {akis}\n", metin)
                for yasak in YASAK_CLAUDE:
                    self.assertNotIn(yasak, metin)
        self.assertTrue((kok / "config" / "skills" / "yh" / "reference" / "saglayicilar.md").is_file())

        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kaldir("gemini", KOK, kok=kok)
        self.assertFalse((kok / "commands" / "yh.toml").exists())
        self.assertFalse((kok / "config" / "skills" / "yh").exists())
        self.assertTrue((kok / "config" / "skills" / "mevcut" / "SKILL.md").is_file())

    def test_opencode_komut_ve_skilleri(self) -> None:
        kok = self.ev / ".config" / "opencode"
        kok.mkdir(parents=True)
        (kok / "opencode.json").write_text('{"plugin": []}\n', encoding="utf-8")

        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kur("opencode", KOK, kok=kok, py="py -3")

        self.assertEqual(kur_kullanici.saglayici_durum("opencode", KOK, kok=kok, py="py -3"), ([], [], []))
        for akis in BEKLENEN_AKISLAR:
            cmd = kok / "commands" / f"{akis}.md"
            sk = kok / "skills" / akis / "SKILL.md"
            self.assertTrue(cmd.is_file())
            self.assertTrue(sk.is_file())
            cmd_metin = cmd.read_text(encoding="utf-8")
            self.assertIn("$ARGUMENTS", cmd_metin)
            for yasak in YASAK_CLAUDE:
                self.assertNotIn(yasak, cmd_metin)

        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.saglayici_kaldir("opencode", KOK, kok=kok)
        self.assertFalse((kok / "commands" / "yh.md").exists())
        self.assertTrue((kok / "opencode.json").is_file())

    def test_cli_hepsi_bayragi_ve_kurulu_saglayicilar(self) -> None:
        with mock.patch.object(Path, "home", return_value=self.ev), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kur_kullanici.kurulu_saglayicilar(), [])
            rc = kur_kullanici.main(["--saglayici", "hepsi", "--guncelle"])
            self.assertEqual(rc, 0)
            self.assertEqual(kur_kullanici.kurulu_saglayicilar(), ["codex", "gemini", "opencode"])
            rc_sil = kur_kullanici.main(["--saglayici", "hepsi", "--kaldir", "--evet"])
            self.assertEqual(rc_sil, 0)
            self.assertEqual(kur_kullanici.kurulu_saglayicilar(), [])


if __name__ == "__main__":
    unittest.main()
