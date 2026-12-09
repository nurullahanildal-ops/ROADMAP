"""EKO-KSF-36: öteki projenin olay günlüğünden sayım isteyen madde pakette uyarı alır."""

from __future__ import annotations

import unittest
from types import SimpleNamespace
from typing import Any

from yolharitasi.olcum_yeri import uyari


def madde(baslik: str, kabul: str = "", makine: str = "", ust: Any = None) -> Any:
    return SimpleNamespace(
        baslik=baslik,
        alanlar={"kabul": [kabul]} if kabul else {},
        deger=lambda ad: makine if ad == "makine" else "",
        ust=ust,
    )


class OlcumYeri(unittest.TestCase):
    def test_oteki_proje_gunlugu_uyarir(self) -> None:
        m = madde("Deneme kaydı", "İkinci projede soru sayısı olay günlüğünden yazılır")
        self.assertIn("makine::", uyari(m) or "")
        self.assertIsNotNone(uyari(madde("Öteki proje olaylar.jsonl sayımı")))

    def test_makine_kisiti_varsa_susar(self) -> None:
        kabul = "başka projenin olaylar.jsonl sayımı"
        self.assertIsNone(uyari(madde("Sayım", kabul, makine="ana")))
        self.assertIsNone(uyari(madde("Sayım", kabul, ust=madde("Üst", makine="ana"))))

    def test_kendi_gunlugu_ya_da_gunluksuz_susar(self) -> None:
        self.assertIsNone(uyari(madde("Soru sayısı olay günlüğünden")))
        self.assertIsNone(uyari(madde("Öteki projede deneme yapılır")))


if __name__ == "__main__":
    unittest.main()
