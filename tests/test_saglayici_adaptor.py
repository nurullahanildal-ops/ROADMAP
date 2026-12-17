"""Sağlayıcıdan bağımsız `/yh*` ince adaptör testleri (Antigravity, OpenCode, Codex, claude -p)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import adaptor

KOK = Path(__file__).resolve().parent.parent
BEKLENEN_AKISLAR = ("yh", "yh-kos", "yh-kur", "yh-fikir", "yh-soru", "yh-sorgula", "yh-yapilanlar", "yh-ikinci")


class SaglayiciAdaptorTesti(unittest.TestCase):
    def test_sekiz_akis_ve_dort_saglayici_tam(self) -> None:
        self.assertEqual(tuple(x[0] for x in adaptor.AKISLAR), BEKLENEN_AKISLAR)
        self.assertEqual(set(adaptor.SAGLAYICILAR), {"antigravity", "opencode", "codex", "claude-p"})
        for _, _, kaynak, _ in adaptor.AKISLAR:
            self.assertTrue((KOK / kaynak).is_file(), f"kanonik kaynak yok: {kaynak}")

    def test_ince_adaptorler_claude_primitifi_sizdirmaz_ve_mantik_kopyalamaz(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            yollar = adaptor.hepsini_uret(Path(d))
            self.assertEqual(len(yollar), len(BEKLENEN_AKISLAR) * len(adaptor.SAGLAYICILAR))
            for yol in yollar:
                metin = yol.read_text(encoding="utf-8")
                self.assertLessEqual(len(metin.splitlines()), 18, f"adaptör ince kalmalı: {yol}")
                self.assertIn("yh.py", metin)
                self.assertIn("skills/yh/SKILL.md", metin)
                for yasak in ("EnterPlanMode", "ExitPlanMode", "AskUserQuestion", "model: sonnet"):
                    self.assertNotIn(yasak, metin, f"{yol} içinde Claude-özel ifade: {yasak}")

    def test_depodaki_uretilen_adaptorler_guncel(self) -> None:
        kok = KOK / "araclar" / "adaptorler"
        for saglayici in adaptor.SAGLAYICILAR:
            for akis in BEKLENEN_AKISLAR:
                hedef = kok / saglayici / f"{akis}.md"
                self.assertTrue(hedef.is_file(), f"eksik adaptör: {hedef}")
                self.assertEqual(hedef.read_text(encoding="utf-8"), adaptor.adaptor_metni(saglayici, akis))


if __name__ == "__main__":
    unittest.main()
