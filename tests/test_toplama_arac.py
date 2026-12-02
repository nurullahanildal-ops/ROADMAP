"""MOT-BAS-30b: toplama araç denetimi: var / yok, kurmaz."""

from __future__ import annotations

import unittest

from yolharitasi import toplama_arac


def _bul(var: set[str]):
    return lambda k: f"C:/bin/{k}" if k in var else None


class AracDenetimTesti(unittest.TestCase):
    def test_hepsi_var(self) -> None:
        s = toplama_arac.denetle(_bul({"git", "uvx", "npx"}))
        self.assertTrue(all(x["var"] for x in s))
        self.assertIn("Hepsi kurulu", toplama_arac.metin(s))

    def test_eksik_kurulum_adimi_ve_soru(self) -> None:
        s = toplama_arac.denetle(_bul({"git", "uvx"}))
        self.assertEqual([x["ad"] for x in s if not x["var"]], ["npx"])
        m = toplama_arac.metin(s)
        self.assertIn("--version", m)
        self.assertIn("Node.js", m)
        self.assertIn("onaylamadan kurmam", m)
        self.assertNotIn("uv\u200b", m)

    def test_git_town_istenmez(self) -> None:
        """K-0211: dal i\u015fi d\u00fcz git; git-town ara\u00e7 listesinde yok, kurulumu \u00f6nerilmez."""
        s = toplama_arac.denetle(_bul({"git", "uvx", "npx"}))
        self.assertEqual([x["ad"] for x in s], ["git", "uvx", "npx"])
        self.assertNotIn("git-town", toplama_arac.metin(toplama_arac.denetle(_bul(set()))))

    def test_hicbiri_yok(self) -> None:
        s = toplama_arac.denetle(_bul(set()))
        self.assertEqual(sum(1 for x in s if not x["var"]), 3)

    def test_denetim_acikken_imza_uyarisi(self) -> None:
        """MOT-BAS-107: Akıllı Uygulama Denetimi açıksa kurulum adımından önce imza uyarısı."""
        s = toplama_arac.denetle(_bul({"git", "uvx"}))
        m = toplama_arac.metin(s, True)
        self.assertIn("Get-AuthenticodeSignature", m)
        self.assertLess(m.index("Get-AuthenticodeSignature"), m.index("Node.js"))
        self.assertNotIn("Get-AuthenticodeSignature", toplama_arac.metin(s, False))
        self.assertNotIn("Get-AuthenticodeSignature", toplama_arac.metin(s))

    def test_akilli_denetim_okunamazsa_none(self) -> None:
        from unittest import mock

        with mock.patch.object(toplama_arac.sys, "platform", "linux"):
            self.assertIsNone(toplama_arac.akilli_denetim())

    def test_kurmaz(self) -> None:
        import subprocess
        from unittest import mock

        with mock.patch.object(subprocess, "run") as r, mock.patch.object(subprocess, "Popen") as p:
            toplama_arac.metin(toplama_arac.denetle(_bul(set())))
        r.assert_not_called()
        p.assert_not_called()


if __name__ == "__main__":
    unittest.main()
