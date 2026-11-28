"""MOT-BAS-26b: kurulum yarım proje maddesinin altına kanonik sırayla `hat:: yarim` adım maddelerini açar."""

import unittest

from tests.ornek import KasaTesti
from yolharitasi import kos, yarim


class HatMaddeleriTesti(KasaTesti):
    def _adimlar(self) -> list:
        kod = yarim.kurulum_dugumu(self.ayar)  # önce düğüm, sonra harita yüklenir
        k = self.harita().madde(kod)
        return [c for c in k.cocuklar if c.deger("hat") == "yarim"]

    def test_kanonik_sirada_acilir(self) -> None:
        adimlar = self._adimlar()
        self.assertEqual([c.deger("asama") for c in adimlar], [k.lower() for k, _, _ in yarim.SIRA])
        for c in adimlar:
            self.assertTrue(c.deger("kabul").startswith("Claude: yh "), c.deger("kabul"))
            self.assertNotIn("<ID>", c.deger("kabul"))

    def test_tekrar_acmaz(self) -> None:
        ilk = [c.kod for c in self._adimlar()]
        self.assertEqual([c.kod for c in self._adimlar()], ilk)
        self.assertEqual(yarim.hat_maddeleri(self.ayar, yarim.kurulum_dugumu(self.ayar)), [])

    def test_kos_ilk_adimi_verir(self) -> None:
        ilk = self._adimlar()[0]
        paket = kos.sonraki(self.ayar, baslat=False)
        self.assertTrue(paket.startswith(f"PAKET {ilk.kod}"), paket[:120])


if __name__ == "__main__":
    unittest.main()
