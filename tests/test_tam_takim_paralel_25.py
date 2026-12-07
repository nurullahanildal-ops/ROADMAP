"""MOT-VRM-25: tam takım süreç sayısı makinenin çekirdeğine göre; tarifteki sayı üstün."""

import unittest
from types import SimpleNamespace
from typing import Any

from yolharitasi import kos


def _ayar(**kos_ayari: Any) -> Any:
    return SimpleNamespace(ham={"kos": kos_ayari})


class ParalelVarsayilaniTesti(unittest.TestCase):
    def test_cekirdegin_yarisi_dort_ile_sekiz_arasi(self) -> None:
        for cekirdek, beklenen in ((None, 4), (2, 4), (8, 4), (12, 6), (16, 8), (64, 8)):
            self.assertEqual(kos._paralel_varsayilani(cekirdek), beklenen, cekirdek)

    def test_tarifteki_sayi_ustun(self) -> None:
        self.assertEqual(kos.tam_takim_paralel(_ayar(tam_takim_paralel=3)), 3)
        self.assertEqual(kos.tam_takim_paralel(_ayar()), kos.TAM_TAKIM_PARALEL)

    def test_uzak_makine_icin_ayarsizsa_sifir(self) -> None:
        self.assertEqual(kos._ayarli_paralel(_ayar()), 0)
        self.assertEqual(kos._ayarli_paralel(_ayar(tam_takim_paralel=2)), 2)


if __name__ == "__main__":
    unittest.main()
