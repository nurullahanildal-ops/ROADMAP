"""MOT-CEK-14d: son evre kategorisi Roadmap'te ve pano dal seçicisinde etiketli görünür."""

import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_modulu
from yolharitasi.harita import Harita
from yolharitasi.haritaveri import _dallar

KOK = Path(__file__).resolve().parent.parent


class SonEvreEtiketiTesti(unittest.TestCase):
    def test_yayin_son_evre(self) -> None:
        a = ayar_modulu.yukle(KOK)
        self.assertEqual({k.kod: k.evre for k in a.kategoriler}.get("YAY"), "son")

    def test_dal_seciciside_evre(self) -> None:
        h = Harita.yukle(ayar_modulu.yukle(KOK))
        evreler = {d["ad"]: d.get("evre", "") for d in _dallar(h)}
        self.assertEqual(evreler.get("Yayın"), "son")
        self.assertEqual(evreler.get("Motor", ""), "")


if __name__ == "__main__":
    unittest.main()
