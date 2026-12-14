"""Kendini geliştirme planı (kişi isteği 2026-12-15): koşu takılınca ayrı çözüm planı açar, plan sıranın önüne girer,
plan bitince asıl madde taze denemeyle döner."""

from __future__ import annotations

from tests.kos_taban import KosTabani
from yolharitasi import islem, kos, olay


class KosGelisimTesti(KosTabani):
    def _teshise_kadar(self) -> None:
        kos.sonraki(self.ayar)
        kos.kaydet(self.ayar, self.bir, "durum: kapanmadı · araç yok")
        kos.sonraki(self.ayar)
        self.assertTrue(kos.kaydet(self.ayar, self.bir, "durum: kapanmadı · yine araç yok").startswith("TEŞHİS"))
        p = kos.sonraki(self.ayar)
        self.assertIn("geliştirme = önce bir araç", p, "teşhis paketi yeni sınıfı anlatır")

    def _plan(self) -> tuple[str, list[str]]:
        h = self.harita()
        acik = [s for s in h.sorunlar.values() if s.durum == "acik" and s.madde == self.bir]
        self.assertEqual(len(acik), 1, acik)
        plan = acik[0].cozum
        assert plan
        return plan, [c.id for c in h.madde(plan).cocuklar]

    def test_ayikla_plan_ve_es_adlar(self) -> None:
        t = kos.teshis_ayikla("teşhis: geliştirme · neden: CSV okuyucu yok · plan: okuyucu yaz | testini yaz")
        self.assertEqual(t and (t["sinif"], t["plan"]), ("gelistir", "okuyucu yaz | testini yaz"))
        self.assertEqual((kos.teshis_ayikla("teshis: gelistir · neden: x") or {}).get("sinif"), "gelistir")
        self.assertEqual(kos.plan_adimlari("a | b; c |  | d|e|f|g"), ["a", "b", "c", "d", "e"])

    def test_teshis_gelistirme_plani_onde_sonra_asil_ise_doner(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(
            self.ayar, self.bir, "teşhis: geliştirme · neden: veri dönüştürme aracı yok · plan: aracı yaz | aracı sına"
        )
        self.assertIn("önce plan", k)
        self.assertIn("zincir sürer", k)
        plan, adimlar = self._plan()
        h = self.harita()
        self.assertEqual(len(adimlar), 2)
        self.assertEqual(h.madde(plan).deger("oncelik"), "P0")
        self.assertEqual(h.madde(plan).deger("gelisim"), "1")
        for a in adimlar:
            self.assertEqual(h.madde(a).deger("oncelik"), "P0")
        self.assertIn(adimlar[0], h.kenarlar().get(adimlar[1], []), "adımlar sıralı")
        self.assertIn(plan, h.kenarlar().get(self.bir, []), "asıl madde plana bağlı")
        self.assertEqual(h.madde(self.bir).kutu, "!")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(adimlar[0])}"), "plan sıranın önünde")
        islem.bitti(self.ayar, adimlar[0], "test 1/1")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(adimlar[1])}"))
        islem.bitti(self.ayar, adimlar[1], "test 1/1")
        h = self.harita()
        self.assertEqual(h.madde(plan).kutu, "x", "son adımla plan kendiliğinden biter")
        self.assertFalse([s for s in h.sorunlar.values() if s.durum == "acik" and s.madde == self.bir], "sorun kapanır")
        self.assertEqual(kos.denemeler(self.ayar, self.bir), 0, "asıl madde taze denemeyle döner")
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.bir)}"))

    def test_ilk_denemede_erken_gelistirme(self) -> None:
        kos.sonraki(self.ayar)
        ozet = "durum: kapanmadı · teşhis: geliştirme · neden: şablon üretici yok · plan: üreticiyi yaz"
        k = kos.kaydet(self.ayar, self.bir, ozet)
        self.assertIn("önce plan", k, "iki deneme beklenmez")
        plan, adimlar = self._plan()
        self.assertEqual(len(adimlar), 1)
        self.assertFalse(
            [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == "kos_deneme" and x.get("id") == self.bir],
            "erken teşhis boşa deneme sayılmaz",
        )
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(adimlar[0])}"))

    def test_hata_cok_adimliysa_plan_tek_adimsa_eski_yol(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, "teşhis: hata · neden: ayrıştırıcı bozuk · plan: hatayı yakala | düzelt")
        self.assertIn("hata: önce plan", k)
        self.assertEqual(len(self._plan()[1]), 2)

    def test_hata_tek_adimsa_eski_cozum_maddesi(self) -> None:
        self._teshise_kadar()
        k = kos.kaydet(self.ayar, self.bir, "teşhis: hata · neden: ayrıştırıcı bozuk · plan: düzelt")
        self.assertIn("çözüm maddesi", k)
        plan, adimlar = self._plan()
        self.assertEqual(adimlar, [])
        self.assertIsNone(self.harita().madde(plan).deger("gelisim"))

    def test_ic_ice_plan_siniri(self) -> None:
        kos.sonraki(self.ayar)
        kos.kaydet(self.ayar, self.bir, "durum: kapanmadı · teşhis: geliştirme · neden: a · plan: a yaz")
        hedef = self._plan()[1][0]
        for kat in range(2, kos.GELISIM_DERINLIK + 2):
            self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(hedef)}"))
            k = kos.kaydet(self.ayar, hedef, f"durum: kapanmadı · teşhis: geliştirme · neden: k{kat} · plan: k{kat} yaz")
            if kat > kos.GELISIM_DERINLIK:
                self.assertTrue(k.startswith("DUR"), k)
                self.assertIn("iç içe", k)
                return
            self.assertIn(f"kat {kat}", k)
            h = self.harita()
            s = [x for x in h.sorunlar.values() if x.durum == "acik" and x.madde == hedef]
            hedef = h.madde(s[0].cozum or "").cocuklar[0].id
        self.fail("sınır çalışmadı")

    def test_sozlesme_eksik_yetenek_kurali(self) -> None:
        self.assertIn("teşhis: geliştirme", kos.SOZLESME)
