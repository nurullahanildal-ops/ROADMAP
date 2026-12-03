"""MOT-BAS-75b: amaç aşamasında tur sonu tek açık uçlu soru; kişi ölçüt vermezse ölçülebilir kabul önerisi."""

from __future__ import annotations

import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def amac_bolumu() -> str:
    s = (KOK / "skills/yh/reference/hat.md").read_text(encoding="utf-8")
    i = s.index("## amac: amaç ve kapsam")
    return s[i : s.index("\n## ", i + 1)]


class TurSonuSoruTest(unittest.TestCase):
    def test_tek_acik_uclu_soru(self) -> None:
        b = amac_bolumu()
        self.assertIn("**Tur sonu açık uçlu soru (MOT-BAS-75b):**", b)
        self.assertIn("tek açık uçlu soru", b)
        self.assertIn("Atlanan", b)
        self.assertIn("Seçenek sunulmaz", b)

    def test_soru_siniri_ve_suzgec(self) -> None:
        b = amac_bolumu()
        self.assertIn("4 soru sınırına dahil", b)
        self.assertIn("süzgecinden geçer", b)

    def test_cevap_amac_karari(self) -> None:
        b = amac_bolumu()
        self.assertIn("`yh karar --konu amac`", b)
        self.assertIn('"yok" cevabı karar açmaz', b)

    def test_olculebilir_kabul_onerisi(self) -> None:
        b = amac_bolumu()
        self.assertIn("`--bitti` ölçütü vermezse ölçülebilir ölçüt öner", b)
        self.assertIn("ölçülemeyen ölçüt yazılmaz", b)
        self.assertIn("onaylar ya da düzeltir", b)

    def test_75a_bozulmadi(self) -> None:
        b = amac_bolumu()
        self.assertIn("Tur başına en çok 4 soru", b)
        self.assertIn("Kanıt: karar kimlikleri + kilometre sayısı", b)


if __name__ == "__main__":
    unittest.main()
