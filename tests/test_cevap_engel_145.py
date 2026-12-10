"""MOT-KOS-145: açık dış / engel sorunu olan madde karar cevabıyla koşuya geri açılmaz."""
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, suzgec
from yolharitasi.sira import elle_oturum_mu


class IfadeTest(unittest.TestCase):
    def test_kosu_durunca_birlikte(self) -> None:
        k0869 = "Kuyruktan çıkarılsın, uygun bir günde koşu durdurulup birlikte yapılsın"
        self.assertTrue(elle_oturum_mu(k0869))
        self.assertTrue(elle_oturum_mu("kişi 2026-12-10: " + k0869))
        self.assertTrue(elle_oturum_mu("Koşu durdurulup taşınsın"))
        self.assertTrue(elle_oturum_mu("Kuyruktan çıkarılsın, birlikte yapalım"))
        self.assertFalse(elle_oturum_mu("Kuyruktan çıkarılsın"))
        self.assertFalse(elle_oturum_mu("Koşu durdurulmasın, şimdi yap"))


class CevapEngelTest(KasaTesti):
    def _kur(self, tur: str) -> dict:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-2b", ["7 gün", "30 gün"], "7 gün")
        self.sid = islem.sorun(self.ayar, "ui-ajn-2b", "Dış hizmet yanıt vermiyor", tur)["sorun"]
        # dış / engel kaydı kutuyu [!] yapar; sonraki karar sorusu yeniden [?] yapar
        suzgec.suz(self.ayar, "Kaç kopya saklansın?", "ui-ajn-2b", ["1", "2"], "1")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "?")
        return suzgec.cevap(self.ayar, "ui-ajn-2b", "1")

    def test_acik_dis_ve_engel_kutuyu_bosaltmaz(self) -> None:
        for tur in ("dis", "engel"):
            with self.subTest(tur=tur):
                self.tearDown()
                self.setUp()
                r = self._kur(tur)
                self.assertFalse(r["acildi"])
                m = self.harita().madde("ui-ajn-2b")
                self.assertEqual((m.kutu, m.deger("karar")), ("!", r["karar"]))
                islem.kapat(self.ayar, self.sid, "hizmet döndü")
                self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, " ")


if __name__ == "__main__":
    unittest.main()
