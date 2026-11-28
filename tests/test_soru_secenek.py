from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, suzgec
from yolharitasi.hata import YhHata


class SoruSecenekTesti(KasaTesti):
    """MOT-HRT-15a: her kişi sorusu soru cümlesi + en az 2 örnek cevap + öneri taşır."""

    def test_seceneksiz_ve_onerisiz_reddedilir(self) -> None:
        kimlik = next(iter(self.harita().maddeler))
        with self.assertRaises(YhHata):
            suzgec.suz(self.ayar, "Biçim ne olsun?", kimlik, [], "")
        with self.assertRaises(YhHata):
            suzgec.suz(self.ayar, "Biçim ne olsun?", kimlik, ["a", "b"], "")

    def test_kapi_sorusu_kalip(self) -> None:
        m = next(iter(self.harita().maddeler.values()))
        soru, sec, oneri = suzgec.kapi_sorusu(m, "kapı: kişi")
        self.assertTrue(soru.rstrip().endswith("?") or "onaylıyor musun?" in soru)
        self.assertIn("onaylıyor musun?", soru)
        self.assertEqual(len(sec), 3)
        self.assertEqual(oneri, sec[0])

    def test_kapi_sorusu_maddeye_ozgu(self) -> None:
        """MOT-HRT-28b: seçenekler kalıp değil; maddenin konusu / kabulü / kapı nedeni geçer, onay olmayanlar ret sayılır."""
        m = next(iter(self.harita().maddeler.values()))
        for neden, iz in (("kapı: kişi (repo açma)", "repo açma"), ("kapı: korunan yol (ayar.toml)", "ayar.toml"),
                          ("kapı: kişi kategorisi", "öbür işler")):
            with self.subTest(neden):
                soru, sec, oneri = suzgec.kapi_sorusu(m, neden)
                self.assertTrue(set(sec).isdisjoint(suzgec.KALIP_SECENEK))
                self.assertIn(iz, " ".join([soru, *sec]))
                self.assertTrue(suzgec._onay_mi(sec[0]))
                self.assertFalse(suzgec._onay_mi(sec[1]))
                self.assertFalse(suzgec._onay_mi(sec[2]))
                self.assertIn(suzgec.KAPI_SORUSU, soru)

    def test_eksik_doldur_bos_secenek(self) -> None:
        m = next(x for x in self.harita().maddeler.values() if x.yaprak and x.kutu == " ")
        islem.sorun(self.ayar, m.id, "Hangisi olsun", "karar")
        self.assertIn(m.kod, suzgec.eksik_doldur(self.ayar))
        mm = self.harita().madde(m.id)
        self.assertEqual(len(mm.alanlar["secenek"]), 3)
        self.assertTrue(mm.deger("soru").endswith("onaylıyor musun?"))
        self.assertTrue(mm.deger("oneri"))
        self.assertEqual(suzgec.eksik_doldur(self.ayar), [], "ikinci kez dokunmaz")
        _ = kos
