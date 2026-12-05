"""MOT-BAS-137c (F-0059): içerik şablonu yüklenir, kategorileri eşsiz, bitti tanımı dolu, paylaşım kişi kapısında."""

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

AD = "icerik"
KAPIDA = ("PAY", "PAR", "HES")


class IcerikSablonTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.sab = sablon_oku(AD)
        self.kodlar = [k["kod"] for k in self.sab["kategori"]]

    def test_kategoriler_essiz_ve_konular_var(self) -> None:
        self.assertEqual(self.sab["ad"], AD)
        self.assertEqual(len(self.kodlar), len(set(self.kodlar)))
        adlar = [k["ad"] for k in self.sab["kategori"]]
        self.assertEqual(len(adlar), len(set(adlar)))
        for kod in ("KON", "URE", "GOR", "TAK", "PAY", "OLC"):
            self.assertIn(kod, self.kodlar)
        evreler = {k.get("evre", "") for k in self.sab["kategori"]}
        self.assertLessEqual(evreler - {""}, set(hat.EVRE_ADLARI))
        self.assertTrue(self.sab["bitti_tanimi"].strip())

    def test_dis_eylem_kisi_kapisinda(self) -> None:
        for kod in KAPIDA:
            self.assertIn(kod, self.sab["kisi_gereken_kategoriler"])
        self.assertIn("tur:: dis_eylem", self.sab["bitti_tanimi"])
        yayin = next(s for s in self.sab["son_madde"] if s["kod"] == "yayin")
        self.assertTrue(yayin["soru"])
        self.assertIn(yayin["oneri"], yayin["secenek"])

    def test_tablolar_tutarli(self) -> None:
        asamalar = [a["kod"] for a in self.sab["asama"]]
        self.assertEqual(asamalar, [a["kod"] for a in sablon_oku("yazilim")["asama"]])
        for d in self.sab["dal"]:
            self.assertIn(d["kod"].split("-")[0], self.kodlar, d["kod"])
        self.assertLessEqual(set(self.sab["ice_kategori"]), set(self.kodlar))
        self.assertIn(self.sab["ice_varsayilan_kategori"], self.kodlar)
        self.assertNotIn("faktor_bolum", self.sab["son_madde"][-1])
        self.assertEqual(self.sab["faktor_bolum"], sablon_oku("yazilim")["faktor_bolum"])
        self.assertTrue((SABLON_KOKU / AD / "sablon.toml").read_bytes().count(b"\r") == 0)


class IcerikKurulumTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-icerik-"))
        self.addCleanup(gecici_sil, self.kok)

    def test_kurulum_sablonu_yukler(self) -> None:
        kurulum.init(self.kok, sablon=AD)
        a = yukle(self.kok)
        self.assertEqual(a.sablon, AD)
        for kod in KAPIDA:
            self.assertIn(kod, a.kisi_gereken)
        self.assertIn("kişi onayıyla", a.bitti_tanimi)
        self.assertEqual(kategori_bul(a, "paylas post"), "PAY")
        self.assertEqual(kategori_bul(a, "takvim schedule"), "TAK")
        self.assertEqual(kategori_bul(a, "gorsel kapak"), "GOR")
        self.assertEqual(kategori_bul(a, "olcum analytics"), "OLC")
        self.assertEqual(kategori_bul(a, "bilinmeyen"), "URE")
        oneriler = hat.dal_onerileri(a)
        self.assertEqual(next(d for d in oneriler if d["kod"] == "PAY-LAS")["evre"], "son")
        self.assertEqual(faktor.kodlar(a), faktor.FAKTORLER)
        islem.alan_ac(a, "URE-HAT", "Başlangıç", "URE")
        hat.kur(a, "URE-HAT")
        a = yukle(self.kok)
        self.assertIn("yayin", [str(m.deger("sonmadde")) for m in Harita.yukle(a).maddeler.values() if m.deger("sonmadde")])
        for alan, kat, baslik in (
            ("PAY-LAS", "PAY", "İçeriği paylaş"),
            ("PAR-REK", "PAR", "Reklam harcaması yap"),
            ("HES-ACI", "HES", "Platform hesabı aç"),
        ):
            islem.alan_ac(a, alan, baslik, kat)
            kimlik = islem.ekle(a, alan, baslik)
            h = Harita.yukle(a)
            self.assertEqual(sira.kapi(h, h.madde(kimlik), otomatik=True), "kapı: kişi kategorisi", kat)
        self.assertEqual([b.mesaj for b in dogrula(yukle(self.kok)) if b.seviye == "hata"], [])


if __name__ == "__main__":
    unittest.main()
