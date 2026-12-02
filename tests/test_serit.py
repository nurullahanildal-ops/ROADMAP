"""MOT-BAS-111a: şerit simülasyonu."""

from __future__ import annotations

import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import olay, serit
from yolharitasi.harita import Harita
from yolharitasi.serit import Is


class SimuleTesti(unittest.TestCase):
    def test_bagimsiz_tavan(self) -> None:
        isler = [Is(k, "D", 1.0, [], [f"{k}.py"]) for k in "abcd"]
        s = serit.simule(isler, 2)
        self.assertEqual(s.bitis, 2.0)
        self.assertAlmostEqual(s.hizlanma, 2.0)
        self.assertEqual(s.dal_ajan, {"D": 2})
        self.assertEqual(s.darbogaz, "tavan 2")

    def test_tavan_1_seri(self) -> None:
        s = serit.simule([Is(k, "D", 2.0, [], [f"{k}.py"]) for k in "ab"], 1)
        self.assertEqual((s.bitis, s.hizlanma, s.darbogaz), (4.0, 1.0, "tavan 1"))

    def test_bagimlilik_kritik_yol(self) -> None:
        isler = [Is("a", "D", 1, [], ["a.py"]), Is("b", "D", 3, ["a"], ["b.py"]), Is("c", "E", 1, [], ["c.py"])]
        s = serit.simule(isler, 3)
        b = next(y for y in s.yerlesim if y.kod == "b")
        self.assertEqual(b.basla, 1.0)
        self.assertEqual(s.bitis, 4.0)
        self.assertEqual(s.kritik, ["a", "b"])
        self.assertTrue(s.darbogaz.startswith("kritik yol (a > b)"))

    def test_ortak_dosya_bekletir(self) -> None:
        isler = [Is("a", "D", 1, [], ["x/m.py"]), Is("b", "E", 1, [], ["x/m.py"]), Is("c", "E", 1, [], ["c.py"])]
        s = serit.simule(isler, 3)
        self.assertEqual(s.bitis, 2.0)
        self.assertIn("ortak dosya (x/m.py", s.darbogaz)
        self.assertEqual(s.dal_ajan, {"D": 1, "E": 1})

    def test_dosyasiz_herkesle_cakisir(self) -> None:
        s = serit.simule([Is("a", "D", 1, [], []), Is("b", "D", 1, [], ["b.py"])], 3)
        self.assertEqual(s.bitis, 2.0)

    def test_dongu_cozulmez(self) -> None:
        s = serit.simule([Is("a", "D", 1, ["b"], ["a.py"]), Is("b", "D", 1, ["a"], ["b.py"])], 2)
        self.assertEqual(s.cozulmeyen, ["a", "b"])
        self.assertIn("çözülmeyen", s.darbogaz)

    def test_bos(self) -> None:
        self.assertEqual(serit.simule([], 3).darbogaz, "iş yok")


class AgirlikTesti(unittest.TestCase):
    def test_efor_medyani(self) -> None:
        o = [{"olay": "kos_kaydet", "kademe": "sonnet-medium", "sure": s} for s in (100, 200, 300)]
        o += [{"olay": "kos_kaydet", "kademe": "opus-high", "sure": s} for s in (800, 1000)]
        o += [{"olay": "kos_kaydet", "kademe": "x"}, {"olay": "bitti", "kademe": "x", "sure": 5}]
        a = serit.efor_agirliklari(o)
        self.assertEqual(set(a), {"sonnet-medium", "opus-high"})
        self.assertAlmostEqual(a["sonnet-medium"], 200 / 300)
        self.assertAlmostEqual(a["opus-high"], 900 / 300)

    def test_gecmis_yok(self) -> None:
        self.assertEqual(serit.efor_agirliklari([]), {})


class HaritaTesti(KasaTesti):
    def test_harita_isleri_ve_tavan(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_kaydet", kademe="sonnet-medium", sure=600)
        olay.yaz(self.ayar.durum_dizini, "kos_kaydet", kademe="opus-high", sure=200)
        h = Harita.yukle(self.ayar)
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(False, "yok")):
            s = serit.hesapla(self.ayar, h)
        self.assertEqual(s.tavan, 1)
        self.assertIn("sınama yok / geçmedi", s.tavan_neden)
        isler = {i.kod: i for i in serit.harita_isleri(h, {"sonnet-medium": 1.5})}
        self.assertEqual(isler["BE-SES-2"].bagimli, [])  # be-ses-1 kapalı
        self.assertEqual(isler["UI-AJN-1b"].bagimli, ["BE-SES-2"])
        self.assertEqual(isler["UI-AJN-1b"].dal, "UI-AJN-1")
        self.assertEqual(isler["BE-SES-3"].dosyalar, ["çekirdek/ses.py"])
        self.assertEqual(isler["BE-SES-2"].dosyalar, [serit.HEPSI])
        self.assertEqual(isler["UI-AJN-1b"].agirlik, 1.5)  # madde efor:: yok: alan notunun efor'u
        self.assertEqual(isler["BE-SES-3"].agirlik, 1.0)  # efor yok: 1
        self.assertIn("tavan 1", serit.metin(s))
        with mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "ok")):
            self.assertGreater(serit.hesapla(self.ayar, h).tavan, 1)


if __name__ == "__main__":
    unittest.main()
