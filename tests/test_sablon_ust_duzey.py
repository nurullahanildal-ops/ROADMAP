"""MOT-BAS-106: şablon TOML'da üst düzey anahtar ilk tablo başlığından önce durur; tablo dizisinin sonuna düşmez."""

from __future__ import annotations

import re
import tomllib
import unittest

from yolharitasi.ayar import SABLON_KOKU


def _ust_duzey_anahtarlar(veri: dict) -> list[str]:
    """Değeri tablo / tablo dizisi olmayan anahtarlar."""
    def tablo_mu(v: object) -> bool:
        return isinstance(v, dict) or (isinstance(v, list) and bool(v) and all(isinstance(x, dict) for x in v))
    return [k for k, v in veri.items() if not tablo_mu(v)]


class SablonUstDuzeyTesti(unittest.TestCase):
    def test_ust_duzey_anahtar_ilk_basliktan_once(self) -> None:
        yollar = sorted(SABLON_KOKU.glob("*/sablon.toml"))
        self.assertTrue(yollar, "şablon bulunamadı")
        for yol in yollar:
            metin = yol.read_text(encoding="utf-8")
            veri = tomllib.loads(metin)
            satirlar = metin.splitlines()
            ilk = next((i for i, s in enumerate(satirlar) if s.lstrip().startswith("[")), len(satirlar))
            onceki = "\n".join(satirlar[:ilk])
            for k in _ust_duzey_anahtarlar(veri):
                ileti = f"{yol.parent.name}: `{k}` ilk tablo başlığından önce olmalı"
                self.assertRegex(onceki, rf"(?m)^{re.escape(k)}\s*=", ileti)

    def test_dedektor_sona_eklenen_anahtari_yakalar(self) -> None:
        veri = tomllib.loads('a = 1\n[[t]]\nx = 1\nb = 2\n')
        self.assertEqual(_ust_duzey_anahtarlar(veri), ["a"])
        self.assertIn("b", veri["t"][-1])


if __name__ == "__main__":
    unittest.main()
