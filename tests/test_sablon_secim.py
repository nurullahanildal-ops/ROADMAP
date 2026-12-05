"""MOT-BAS-138a (F-0059): başlangıç hattı nottan / amaçtan şablon önerir, kişiye tek soru gider, cevap uygulanır."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import hat, kurulum, suzgec
from yolharitasi.ayar import Ayar, sablon_oku, yukle
from yolharitasi.bilgi import karar_yaz
from yolharitasi.dogrula import dogrula
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita


class OneriTesti(unittest.TestCase):
    def test_metinden_sablon(self) -> None:
        for metin, beklenen in (
            ("Kuaför için tanıtım web sitesi", "web-sitesi"),
            ("Trendyol'da ürün bulup satmak", "ticaret"),
            ("YouTube kanalı için içerik üretip paylaşmak", "icerik"),
            ("Kaska takılan parça için 3B model ve baskı", "donanim-3b"),
            ("Muhasebe yazılımı", "yazilim"),
        ):
            with self.subTest(metin=metin):
                self.assertEqual(hat.sablon_oner_metin(metin)[0], beklenen)

    def test_zayif_ya_da_bos_iz_oneri_yok(self) -> None:
        for metin in ("", "Bir şeyler yapalım", "video"):
            with self.subTest(metin=metin):
                self.assertEqual(hat.sablon_oner_metin(metin), ("", ""))


class HatSorusuTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp(prefix="yh-sablon-"))
        self.addCleanup(gecici_sil, self.d)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "", "YH_KOS_SURUCU": ""})
        yama.start()
        self.addCleanup(yama.stop)
        kutu = mock.patch("yolharitasi.suzgec.kutuya_yaz")  # gerçek soru kutusuna yazılmaz
        kutu.start()
        self.addCleanup(kutu.stop)
        self.kok = self.d / "proje"
        self.kok.mkdir()
        kurulum.init(self.kok, "Deneme", "DEN", "yazilim")

    def _kur(self, baslik: str) -> Ayar:
        ayar = yukle(self.kok)
        hat.kur(ayar, hat.varsayilan_alan(ayar), baslik)
        return ayar

    def _sorular(self, ayar: Ayar) -> list:
        return [m for m in Harita.yukle(ayar).maddeler.values() if m.kutu == "?"]

    def test_nottan_tek_soru_onerilen_onde(self) -> None:
        ayar = self._kur("Kuaför için web sitesi")
        sorular = self._sorular(ayar)
        self.assertEqual(len(sorular), 1)
        self.assertEqual(sorular[0].deger("asama"), "amac")
        self.assertEqual(sorular[0].alanlar["secenek"], ["web-sitesi", "yazilim"])
        self.assertEqual(sorular[0].deger("oneri"), "web-sitesi")
        self.assertEqual(hat.sablon_sor(ayar, "web sitesi"), "")

    def test_ayni_sablonda_soru_yok(self) -> None:
        self.assertEqual(self._sorular(self._kur("Muhasebe yazılımı")), [])

    def test_amac_kararindan_sonra_sorulur(self) -> None:
        ayar = self._kur("Başlangıç hattı")
        self.assertEqual(self._sorular(ayar), [])
        karar_yaz(ayar, "Amaç nedir?", "E-ticaret: ürün bulup satmak", "proje", "", "amac", "kisi")
        self.assertIn("ticaret", hat.skill_tara(ayar, koklar=[]))
        self.assertEqual(len(self._sorular(ayar)), 1)

    def test_cevap_sablonu_degistirir(self) -> None:
        ayar = self._kur("Kuaför için web sitesi")
        suzgec.cevap(ayar, self._sorular(ayar)[0].kod, "web-sitesi")
        with hat.secili_hat(ayar):
            pass
        self.assertEqual(ayar.sablon, "web-sitesi")
        self.assertEqual(yukle(self.kok).sablon, "web-sitesi")
        baslik = next(str(a["baslik"]) for a in sablon_oku("web-sitesi")["asama"] if a["kod"] == "dallar")
        h = Harita.yukle(ayar)
        self.assertTrue(any(m.deger("asama") == "dallar" and baslik in m.baslik for m in h.maddeler.values()))
        self.assertEqual([b for b in dogrula(ayar) if b.seviye == "hata"], [])
        self.assertEqual(hat.sablon_uygula(ayar), "")  # bir kez uygulanır

    def test_cevap_simdiki_sablon_degismez(self) -> None:
        ayar = self._kur("Kuaför için web sitesi")
        suzgec.cevap(ayar, self._sorular(ayar)[0].kod, "yazilim")
        self.assertEqual(hat.sablon_uygula(ayar), "")
        self.assertEqual(yukle(self.kok).sablon, "yazilim")


if __name__ == "__main__":
    unittest.main()
