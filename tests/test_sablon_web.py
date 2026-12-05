"""MOT-BAS-137a (F-0059): web sitesi şablonu yüklenir, kategorileri eşsiz, bitti tanımı dolu, yayın kişi kapısında."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from yolharitasi import faktor, hat, islem, kurulum, sira
from yolharitasi.ayar import SABLON_KOKU, sablon_oku, yukle
from yolharitasi.dogrula import dogrula
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita
from yolharitasi.ice import kategori_bul

AD = "web-sitesi"


class WebSablonTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.sab = sablon_oku(AD)
        self.kodlar = [k["kod"] for k in self.sab["kategori"]]

    def test_kategoriler_essiz_ve_konular_var(self) -> None:
        self.assertEqual(self.sab["ad"], AD)
        self.assertEqual(len(self.kodlar), len(set(self.kodlar)))
        adlar = [k["ad"] for k in self.sab["kategori"]]
        self.assertEqual(len(adlar), len(set(adlar)))
        for kod in ("ICR", "TAS", "ALT", "SEO", "YAY"):
            self.assertIn(kod, self.kodlar)
        evreler = {k.get("evre", "") for k in self.sab["kategori"]}
        self.assertLessEqual(evreler - {""}, set(hat.EVRE_ADLARI))
        self.assertTrue(self.sab["bitti_tanimi"].strip())

    def test_yayin_kisi_kapisinda(self) -> None:
        self.assertIn("YAY", self.sab["kisi_gereken_kategoriler"])
        yayin = next(s for s in self.sab["son_madde"] if s["kod"] == "yayin")
        self.assertTrue(yayin["soru"])
        self.assertIn(yayin["oneri"], yayin["secenek"])

    def test_tablolar_tutarli(self) -> None:
        asamalar = [a["kod"] for a in self.sab["asama"]]
        self.assertEqual(asamalar, [a["kod"] for a in sablon_oku("yazilim")["asama"]])
        self.assertEqual(asamalar[-1], "kapanis")
        for d in self.sab["dal"]:
            self.assertIn(d["kod"].split("-")[0], self.kodlar, d["kod"])
        self.assertLessEqual(set(self.sab["ice_kategori"]), set(self.kodlar))
        self.assertIn(self.sab["ice_varsayilan_kategori"], self.kodlar)
        self.assertNotIn("faktor_bolum", self.sab["son_madde"][-1])
        self.assertEqual(self.sab["faktor_bolum"], sablon_oku("yazilim")["faktor_bolum"])
        self.assertTrue((SABLON_KOKU / AD / "sablon.toml").read_bytes().count(b"\r") == 0)


class WebKurulumTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-web-"))
        self.addCleanup(gecici_sil, self.kok)

    def test_kurulum_sablonu_yukler(self) -> None:
        kurulum.init(self.kok, sablon=AD)
        a = yukle(self.kok)
        self.assertEqual(a.sablon, AD)
        self.assertIn("YAY", a.kisi_gereken)
        self.assertIn("kişi onayıyla", a.bitti_tanimi)
        self.assertEqual(kategori_bul(a, "yayin deploy"), "YAY")
        self.assertEqual(kategori_bul(a, "seo sitemap"), "SEO")
        self.assertEqual(kategori_bul(a, "bilinmeyen"), "SAY")
        oneriler = hat.dal_onerileri(a)
        self.assertEqual(next(d for d in oneriler if d["kod"] == "YAY-CIK")["evre"], "son")
        self.assertEqual(faktor.kodlar(a), faktor.FAKTORLER)
        islem.alan_ac(a, "SAY-HAT", "Başlangıç", "SAY")
        hat.kur(a, "SAY-HAT")
        a = yukle(self.kok)
        self.assertIn("yayin", [str(m.deger("sonmadde")) for m in Harita.yukle(a).maddeler.values() if m.deger("sonmadde")])
        islem.alan_ac(a, "YAY-CIK", "Yayın", "YAY")
        kimlik = islem.ekle(a, "YAY-CIK", "Siteyi yayına al")
        h = Harita.yukle(a)
        self.assertEqual(sira.kapi(h, h.madde(kimlik), otomatik=True), "kapı: kişi kategorisi")
        self.assertEqual([b.mesaj for b in dogrula(yukle(self.kok)) if b.seviye == "hata"], [])


if __name__ == "__main__":
    unittest.main()
