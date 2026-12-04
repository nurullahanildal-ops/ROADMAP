"""MOT-KOS-105h: `yh makine denetle` uzak claude sürümünü yerelle karşılaştırır (sahte çalıştırıcı; gerçek ağ yok)."""

from __future__ import annotations

import unittest

from yolharitasi import makine, uzak_ssh

M = makine.Makine(ad="ikinci", ssh="k@h", kok="D:/p")


def _cikti(claude: str) -> str:
    return "\n".join([
        "YH|ssh|ok|baglandi", "YH|git|ok|git version 2.45.0", "YH|python|ok|Python 3.12.4",
        "YH|node|ok|v20.1.0", f"YH|claude|ok|{claude}", "YH|claude-giris|ok|giris var",
        "YH|yh|ok|0.9", "YH|bagimlilik|ok|tomllib",
    ])


def _denetle(claude: str, yerel: str | None) -> makine.Bulgu:
    b = makine.denetle(M, lambda m, betik: uzak_ssh.Sonuc(0, _cikti(claude), ""), yerel_claude=yerel)
    return {x.ad: x for x in b}["claude"]


class ClaudeSurumKarsilastir(unittest.TestCase):
    def test_uzak_eski_eksik(self) -> None:
        b = _denetle("2.0.14 (Claude Code)", "2.1.3 (Claude Code)")
        self.assertFalse(b.tamam)
        self.assertIn("uzak 2.0.14 < yerel 2.1.3", b.ayrinti)
        self.assertIn("claude update", b.ayrinti)

    def test_ayni_surum_hazir(self) -> None:
        b = _denetle("2.1.3 (Claude Code)", "2.1.3 (Claude Code)")
        self.assertTrue(b.tamam)
        self.assertIn("yerel 2.1.3", b.ayrinti)

    def test_uzak_yeni_hazir(self) -> None:
        self.assertTrue(_denetle("2.2.0 (Claude Code)", "2.1.3").tamam)

    def test_yerel_yoksa_bulgu_aynen(self) -> None:
        b = _denetle("2.0.14 (Claude Code)", None)
        self.assertTrue(b.tamam)
        self.assertEqual(b.ayrinti, "2.0.14 (Claude Code)")

    def test_uzak_claude_yoksa_degismez(self) -> None:
        b = makine.claude_karsilastir([makine.Bulgu("claude", False, "")], "2.1.3")
        self.assertEqual(b, [makine.Bulgu("claude", False, "")])

    def test_rapor_eksik_sayar(self) -> None:
        b = makine.denetle(M, lambda m, betik: uzak_ssh.Sonuc(0, _cikti("1.0.0"), ""), yerel_claude="2.1.3")
        self.assertIn("eksik 1: claude", makine.rapor(M, b))

    def test_sahte_calistiricida_yerel_sorulmaz(self) -> None:
        # yerel_claude verilmez + sahte çalıştırıcı: yerel claude çağrılmaz, karşılaştırma yok
        b = {x.ad: x for x in makine.denetle(M, lambda m, betik: uzak_ssh.Sonuc(0, _cikti("0.1.0"), ""))}
        self.assertTrue(b["claude"].tamam)

    def test_yerel_surum_enjekte(self) -> None:
        self.assertEqual(makine.yerel_claude_surumu(lambda: "2.1.3"), "2.1.3")


if __name__ == "__main__":
    unittest.main()
