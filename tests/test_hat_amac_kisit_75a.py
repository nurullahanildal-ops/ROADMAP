"""MOT-BAS-75a: hat amaç aşaması kısıtları ve var olan malzemeyi sorar; tur başına dört soru sınırı korunur."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def amac_bolumu() -> str:
    s = (KOK / "skills/yh/reference/hat.md").read_text(encoding="utf-8")
    i = s.index("## amac: amaç ve kapsam")
    return s[i : s.index("\n## ", i + 1)]


class AmacKisitTest(unittest.TestCase):
    def test_kisit_alt_basliklari(self) -> None:
        b = amac_bolumu()
        self.assertIn("**Kısıtlar:**", b)
        for parca in ("süre", "donanım / platform", "bütçe", "yasal"):
            self.assertIn(parca, b)

    def test_var_olan_malzeme(self) -> None:
        b = amac_bolumu()
        self.assertIn("**Var olan malzeme:**", b)
        for parca in ("not", "prototip", "tasarım", "eski kod"):
            self.assertIn(parca, b)

    def test_dort_soru_siniri_korunur(self) -> None:
        b = amac_bolumu()
        self.assertIn("Tur başına en çok 4 soru", b)
        self.assertIn("sonraki turda", b)
        self.assertIn("Notta / sohbette yazanı sorma", b)
        # numaralı başlık sayısı soru sınırından fazla olabilir; sınır başlık başına değil tur başına
        basliklar = re.findall(r"^\d\. \*\*", b, re.MULTILINE)
        self.assertEqual(len(basliklar), 6)

    def test_kanit_ve_konu_degismez(self) -> None:
        b = amac_bolumu()
        self.assertIn("konu `amac`", b)
        self.assertIn("Kanıt: karar kimlikleri + kilometre sayısı", b)


if __name__ == "__main__":
    unittest.main()
