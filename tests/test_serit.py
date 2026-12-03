"""MOT-BAS-111a: şerit simülasyonu."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import olay, serit
from yolharitasi.cli import calistir
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata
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


class KapsamTesti(KasaTesti):
    """MOT-BAS-111b: kuru dalganın simülasyon kipi; dal ya da fikir kapsamı."""

    def test_dal_kapsami(self) -> None:
        h = Harita.yukle(self.ayar)
        s, ad = serit.hesapla_kapsam(self.ayar, h, "UI-AJN-2", tavan=2)
        self.assertEqual(ad, "dal UI-AJN-2")
        kodlar = {y.kod for y in s.yerlesim}
        self.assertTrue(kodlar and all(k.startswith("UI-AJN-2") for k in kodlar), kodlar)
        self.assertTrue(set(s.dal_ajan) <= {"UI-AJN-2a", "UI-AJN-2b"})

    def test_kapsam_disi_bagimlilik_beklenmez(self) -> None:
        h = Harita.yukle(self.ayar)
        s, _ = serit.hesapla_kapsam(self.ayar, h, "UI-AJN-1", tavan=2)
        self.assertEqual([y.kod for y in s.yerlesim], ["UI-AJN-1b"])
        self.assertEqual(s.cozulmeyen, [])  # BE-SES-2 kapsam dışı: düşer

    def test_fikir_kapsami(self) -> None:
        h = Harita.yukle(self.ayar)
        h.madde("BE-SES-3").alanlar["kaynak"] = ["[[F-0099 Deneme fikri]]"]
        with mock.patch.object(Harita, "yukle", return_value=h):
            t = serit.calistir(self.ayar, "f-0099", tavan=3)
        self.assertIn("fikir F-0099", t)
        self.assertIn("1 iş", t)
        self.assertIn("tavan 3 (elle)", t)
        with self.assertRaises(YhHata):
            serit.kapsam(h, "F-0100")

    def test_komut(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(calistir(["--kok", str(self.kok), "kos", "plan", "--serit", "UI-AJN-1", "--tavan", "2"]), 0)
        t = cikti.getvalue()
        self.assertIn("şerit simülasyonu · dal UI-AJN-1", t)
        self.assertIn("dal başına ajan: UI-AJN-1b 1", t)

    def test_kisayol_komut(self) -> None:
        """MOT-BAS-117: `yh serit` tek komutla aynı çıktıyı verir."""
        uzun, kisa = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(uzun):
            calistir(["--kok", str(self.kok), "kos", "plan", "--serit", "UI-AJN-2", "--tavan", "2"])
        with contextlib.redirect_stdout(kisa):
            self.assertEqual(calistir(["--kok", str(self.kok), "serit", "UI-AJN-2", "--tavan", "2"]), 0)
        self.assertEqual(kisa.getvalue(), uzun.getvalue())
        self.assertIn("şerit simülasyonu · dal UI-AJN-2", kisa.getvalue())


if __name__ == "__main__":
    unittest.main()
