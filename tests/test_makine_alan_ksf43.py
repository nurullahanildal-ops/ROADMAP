"""EKO-KSF-43: C diski ve proje düzenlemesi alanları bu depoda masaüstüne (`ana`) bağlı kalır (kişi kuralı
2026-12-10). `[kos] makine_alan` satırı silinir ya da alan kodu yanlış yazılırsa sınır sessizce düşer."""

from __future__ import annotations

import unittest
from pathlib import Path

from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita

KOK = Path(__file__).resolve().parents[1]


class MakineAlanTesti(unittest.TestCase):
    def test_masaustu_alanlari_anaya_bagli_ve_haritada_var(self) -> None:
        ayar = yukle(KOK)
        tablo = ayar.ham.get("kos", {}).get("makine_alan", {})
        self.assertEqual({k: tablo.get(k) for k in ("EKO-DSK", "EKO-KSF")}, {"EKO-DSK": "ana", "EKO-KSF": "ana"})
        kodlar = {m.alan.kod.upper() for m in Harita.yukle(ayar).maddeler.values()}
        self.assertEqual([k for k in tablo if not any(a == k or a.startswith(k + "-") for a in kodlar)], [])


if __name__ == "__main__":
    unittest.main()
