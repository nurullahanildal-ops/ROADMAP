"""MOT-PRJ-14: yazma sınırı konu dışı (başkasının) dosyalarla kendiliğinden genişlemez."""

from __future__ import annotations

import os
import tempfile
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay


class YabanciDosyaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-YBN", "Yabancı", "BE")
        self.kim = islem.ekle(self.ayar, "BE-YBN", "Sınırlı", alanlar={"dosyalar": "src/a.py"})
        with mock.patch.object(kos, "_anlik", return_value={}):
            kos.taban_al(self.ayar, self.kim)

    def _kaydet(self, yollar: list[str], agacta: bool = False) -> str:
        with mock.patch.object(kos, "_anlik", return_value={y: "h" for y in yollar}):
            return kos.kaydet(self.ayar, self.kim, "durum: bitti", agacta=agacta)

    def _genisleme(self) -> list[object]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_genislet"]

    def test_toplu_degisiklik_genisletilmez(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        t = self._kaydet([f"tests/eski_{i}.py" for i in range(kos.GENISLEME_SINIRI + 1)])
        self.assertTrue(t.startswith("TEKRAR") and "yazma sınırı" in t, t)
        self.assertEqual(self._genisleme(), [])
        self.assertNotIn("eski_0", str(self.harita().madde(self.kim).deger("dosyalar")))

    def test_yazi_kaydinda_olmayan_dosya_genisletilmez(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        kos.yazi_kaydet(self.ayar, self.kim, "src/a.py")
        t = self._kaydet(["yabanci.py"])
        self.assertTrue(t.startswith("TEKRAR"), t)
        self.assertEqual(self._genisleme(), [])

    def test_yazi_kaydindaki_dosya_genisletilir_kayit_silinir(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        kos.yazi_kaydet(self.ayar, self.kim, "ek.py")
        t = self._kaydet(["ek.py"])
        self.assertTrue(t.startswith("TAMAM"), t)
        self.assertEqual(len(self._genisleme()), 1)
        self.assertIsNone(kos.yazi_kaydi(self.ayar, self.kim))

    def test_agacta_ana_kok_farki_maddeye_yazilmaz(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        t = self._kaydet(["yabanci.py"], agacta=True)
        self.assertTrue(t.startswith("TAMAM"), t)
        self.assertEqual(self._genisleme(), [])
        self.assertNotIn("yabanci", str(self.harita().madde(self.kim).deger("dosyalar")))

    def test_agacta_isci_ana_koke_yazdiysa_denetlenir(self) -> None:
        islem.bitti(self.ayar, self.kim, "test 1/1")
        kos.yazi_kaydet(self.ayar, self.kim, "kacak.py")
        t = self._kaydet(["kacak.py", "yabanci.py"], agacta=True)
        self.assertTrue(t.startswith("TAMAM"), t)
        self.assertIn("kacak.py", t + str(self.harita().madde(self.kim).deger("dosyalar")))
        self.assertNotIn("yabanci", str(self.harita().madde(self.kim).deger("dosyalar")))


if __name__ == "__main__":
    import unittest

    unittest.main()
