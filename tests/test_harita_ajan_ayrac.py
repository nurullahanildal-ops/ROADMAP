"""Canlı bantta ajan blokları arasında ayraç (MOT-HRT-54)."""
import re
import unittest
from pathlib import Path

SAYFA = Path(__file__).resolve().parents[1] / "harita" / "harita.html"


class AjanAyraciTesti(unittest.TestCase):
    def test_komsu_ajan_bloklari_arasinda_cizgi_ve_bosluk(self) -> None:
        kural = re.search(r"\.cb-ajan\+\.cb-ajan\{([^}]*)\}", SAYFA.read_text(encoding="utf-8"))
        self.assertIsNotNone(kural)
        assert kural is not None
        for parca in ("border-top:1px solid var(--yh-kenar)", "margin-top:", "padding-top:"):
            self.assertIn(parca, kural.group(1))


if __name__ == "__main__":
    unittest.main()
