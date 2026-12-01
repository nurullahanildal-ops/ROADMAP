"""MOT-BAS-30b: toplama araç denetimi: var / yok, kurmaz."""

from __future__ import annotations

import unittest

from yolharitasi import toplama_arac


def _bul(var: set[str]):
    return lambda k: f"C:/bin/{k}" if k in var else None


class AracDenetimTesti(unittest.TestCase):
    def test_hepsi_var(self) -> None:
        s = toplama_arac.denetle(_bul({"git", "git-town", "uvx", "npx"}))
        self.assertTrue(all(x["var"] for x in s))
        self.assertIn("Hepsi kurulu", toplama_arac.metin(s))

    def test_eksik_kurulum_adimi_ve_soru(self) -> None:
        s = toplama_arac.denetle(_bul({"git", "uvx"}))
        self.assertEqual([x["ad"] for x in s if not x["var"]], ["git-town", "npx"])
        m = toplama_arac.metin(s)
        self.assertIn("Uygulama Denetimi", m)
        self.assertNotIn("winget install git-town", m)
        self.assertIn("--version", m)
        self.assertIn("Node.js", m)
        self.assertIn("onaylamadan kurmam", m)
        self.assertNotIn("uv\u200b", m)

    def test_hicbiri_yok(self) -> None:
        s = toplama_arac.denetle(_bul(set()))
        self.assertEqual(sum(1 for x in s if not x["var"]), 4)

    def test_kurmaz(self) -> None:
        import subprocess
        from unittest import mock

        with mock.patch.object(subprocess, "run") as r, mock.patch.object(subprocess, "Popen") as p:
            toplama_arac.metin(toplama_arac.denetle(_bul(set())))
        r.assert_not_called()
        p.assert_not_called()


if __name__ == "__main__":
    unittest.main()
