from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import kutu, surucu, suzgec


class SoruTuruTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)  # test ev dizini testler arası paylaşılır
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))

    def test_eksikler_bulunur(self) -> None:
        a = [e["anahtar"] for e in surucu.eksik_sorular(self.ayar, "site yap")]
        self.assertEqual(a[:3], ["amac", "kabul", "boyut"])
        self.assertLessEqual(len(a), 4)

    def test_dolu_not_soru_uretmez(self) -> None:
        metin = "ekip için küçük bir araç; testi geçerse kabul"
        a = [e["anahtar"] for e in surucu.eksik_sorular(self.ayar, metin)]
        self.assertNotIn("amac", a)
        self.assertNotIn("kabul", a)
        self.assertNotIn("boyut", a)

    def test_tur_kutuya_yazar(self) -> None:
        kimlik = surucu.baslat(self.ayar, "site yap", soru_turu=True)["kimlik"]
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertEqual(len(kutu.bekleyenler()), 1)
        k = surucu.oku(self.ayar, kimlik)
        self.assertEqual(k["soru_turu"], "yapildi")
        self.assertEqual(len(k["sira_sorular"]) + 1, len(surucu.eksik_sorular(self.ayar, "site yap")))  # biri kutuda

    def test_onceki_karar_cevaplar(self) -> None:
        soru = surucu.EKSIKLER[0][2]
        suzgec.karar_yaz(self.ayar, soru, "Kendi işimi hızlandırır", "proje", "", "fikir", "kisi", [], "")
        kimlik = surucu.baslat(self.ayar, "site yap", soru_turu=True)["kimlik"]
        surucu.surdur(self.ayar, kimlik)
        c = surucu.oku(self.ayar, kimlik)["sonuc"]["cevaplar"]
        self.assertEqual(c[0]["karar"], "CEVAP")
        self.assertNotIn(soru, [k.get("soru") for k in kutu.bekleyenler()])

    def test_tur_istenmezse_eski_yol(self) -> None:
        kimlik = surucu.baslat(self.ayar, "site yap")["kimlik"]
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "arastir")


if __name__ == "__main__":
    unittest.main()
