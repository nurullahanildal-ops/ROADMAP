"""MOT-KOS-41d: `/yh-ikinci` komut dosyası, kos.md ve TASARIM bölümü aynı akışı anlatır."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "motor"))

from yolharitasi import komutlar  # noqa: E402


class IkinciKomutTest(unittest.TestCase):
    def test_komut_dosyasi_akisi(self) -> None:
        m = (KOK / "commands" / "yh-ikinci.md").read_text(encoding="utf-8")
        for parca in ("yh ikinci KOD", "--onay", "çıkış 1", "çıkış 2", "yh kos yurut KOD", "yh bitti KOD", "yh devir"):
            self.assertIn(parca, m)
        self.assertNotIn("\r", m)

    def test_komut_haritasinda(self) -> None:
        k = {x["ad"]: x for x in komutlar.komut_listesi()}
        self.assertIn("/yh-ikinci", k)
        self.assertEqual(k["/yh-ikinci"]["arguman"], "KOD [--onay]")
        self.assertTrue(k["/yh-ikinci"]["zaman"])

    def test_kos_md_ve_tasarim_bolumu(self) -> None:
        kos = (KOK / "skills" / "yh" / "reference" / "kos.md").read_text(encoding="utf-8")
        self.assertIn("## İkinci ajan (`/yh-ikinci`", kos)
        tas = (KOK / "docs" / "TASARIM.md").read_text(encoding="utf-8")
        self.assertIn("**İkinci ajan (F-0022, MOT-KOS-41):**", tas)
        self.assertIn("commands/yh-ikinci.md", tas)


if __name__ == "__main__":
    unittest.main()
