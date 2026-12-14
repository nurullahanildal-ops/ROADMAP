"""Not adları (MOT-HRT-10): amaç adda okunur; kod yok, kesme kelime sınırında; taşıyınca bağlantı bozulmaz."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import adlandir, islem, olay
from yolharitasi.dogrula import dogrula


class AdUretimiTesti(unittest.TestCase):
    def test_kod_adda_yok(self) -> None:
        self.assertEqual(adlandir.temizle("MOT-KOS-4 kişi K-0067 ve YAY-HER-2g işi"), "kişi ve işi")

    def test_kesme_kelime_sinirinda_ve_yarim_parantez_yok(self) -> None:
        ad = adlandir.kes("Harita sistemi için hangi öneriler haritaya eklensin ve (kapı korunan yol (.claude", 60)
        self.assertEqual(ad, "Harita sistemi için hangi öneriler haritaya eklensin")
        self.assertEqual(ad.count("("), ad.count(")"))

    def test_sonda_baglac_ve_noktalama_kalmaz(self) -> None:
        self.assertEqual(adlandir.kes("Plan yürütücü alt ajan zinciriyle, ve", 70), "Plan yürütücü alt ajan zinciriyle")
        self.assertEqual(adlandir.kes("Yol haritası motoru çalışsın; ve ile", 70), "Yol haritası motoru çalışsın")

    def test_ilk_cumle_yeter(self) -> None:
        self.assertEqual(
            adlandir.kes(adlandir.temizle("İki yük taşıyan karar çelişiyor. K-0067 başka şey söylüyor"), 70),
            "İki yük taşıyan karar çelişiyor",
        )

    def test_alan_ve_parca_adi(self) -> None:
        self.assertEqual(adlandir.alan_adi("Harita", 1, "Her şeyi tek panelde görmek."), "Harita — Her şeyi tek panelde görmek")
        self.assertEqual(adlandir.alan_adi("Harita", 3, "Her şeyi tek panelde görmek."), "Harita 3 — Her şeyi tek panelde görmek")
        self.assertEqual(adlandir.alan_adi("Çekirdek", 1, ""), "Çekirdek")

    def test_ayir(self) -> None:
        self.assertEqual(adlandir.ayir("Harita 3 — Her şey"), ("Harita", 3, "Her şey"))
        self.assertEqual(adlandir.ayir("Harita"), ("Harita", 1, ""))
        self.assertEqual(adlandir.ayir("Harita — Her şey"), ("Harita", 1, "Her şey"))

    def test_kisi_onayi_karari_madde_basligiyla_adlanir(self) -> None:
        ad = adlandir.karar_adi(
            "K-0026", "MOT-KOS-4 kişi onayı bekliyor (kapı: korunan yol (x)); verilirse", "Alt ajan kuralları hazır gelir"
        )
        self.assertEqual(ad, "K-0026 Kişi onayı bekliyor — Alt ajan kuralları hazır gelir")

    def test_karar_adinda_anilan_kimlikler_kalir(self) -> None:
        ad = adlandir.karar_adi("K-0771", "K-0100 kararı ile K-0649 kararı aynı konuda ('sorgu') farklı cevap?")
        self.assertEqual(ad, "K-0771 K-0100 kararı ile K-0649 kararı aynı konuda ('sorgu') farklı cevap")
        ad = adlandir.karar_adi("K-0767", "EKO-KPT-21 maddesi ('Ajanın çıktısını kayda yaz') ile EKO-KPT-17b maddesi aynı işi")
        self.assertTrue(ad.startswith("K-0767 EKO-KPT-21 maddesi ('Ajanın çıktısını kayda yaz')"), ad)

    def test_kesilen_alintinin_yetim_tirnagi_kalmaz(self) -> None:
        self.assertEqual(adlandir.kes("Motor bulgusu 'iki karar aynı konuda farklı cevap veriyor' yanlış", 40), "Motor bulgusu")
        self.assertEqual(adlandir.kes("K-0100'ü sınayan 'sorgu'yu koru", 70), "K-0100'ü sınayan 'sorgu'yu koru")

    def test_ad_sorunu(self) -> None:
        from pathlib import Path

        self.assertIsNotNone(adlandir.ad_sorunu(Path("F-0001 MOT-KOS-4 kişi onayı.md")))
        self.assertIsNone(adlandir.ad_sorunu(Path("K-0001 K-0100 kararı ile MOT-KOS-4 aynı.md")))
        self.assertIsNotNone(adlandir.ad_sorunu(Path("K-0001 Ad (yarım.md")))
        self.assertIsNone(adlandir.ad_sorunu(Path("K-0001 Düz Türkçe ad.md")))


class TasimaTesti(KasaTesti):
    def _yeni_ad(self, eski: str, amac: str) -> str:
        return next(t.yeni.stem for t in adlandir.toplu_plan(self.ayar) if t.eski.stem == eski and amac in t.yeni.stem)

    def test_toplu_plan_amaci_ada_koyar(self) -> None:
        ad = self._yeni_ad("Ajanlar ekranı", "şirketin bütün ajanları")
        self.assertTrue(ad.startswith("Ajanlar ekranı — "), ad)

    def test_tasi_baglantilar_ve_gorunum_bozulmaz(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Diger.md",
            '---\ntur: alan\nkategori: "[[UI-UX]]"\nkod: UI-DGR\n---\n# Diğer\n\n'
            "bak [[Ajanlar ekranı#^ui-ajn-1|bağ]] ve [[Ajanlar ekranı]]\n",
        )
        islem_once = len(adlandir.kirik_baglantilar(self.ayar))
        sonuc = adlandir.tekil(self.ayar, "Ajanlar ekranı", "Ajanlar ekranı — tüm ajanlar tek ekranda")
        self.assertEqual(sonuc["tasinan"], 1)
        metin = self.not_metni("alanlar/UI-UX/Diger.md")
        self.assertIn("[[Ajanlar ekranı — tüm ajanlar tek ekranda#^ui-ajn-1|bağ]]", metin)
        self.assertIn("[[Ajanlar ekranı — tüm ajanlar tek ekranda]]", metin)
        self.assertEqual(len(adlandir.kirik_baglantilar(self.ayar)), islem_once)  # yeni kırık oluşmadı
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        self.assertIn("ui-ajn-1b", self.harita().maddeler)  # madde kimlikleri ve çapalar yerinde

    def test_toplu_uygula_cakisma_ve_parca(self) -> None:
        plan = adlandir.toplu_plan(self.ayar)
        adlandir.uygula(self.ayar, plan)
        self.assertEqual(adlandir.toplu_plan(self.ayar), [])  # ikinci tur: değişen yok
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])

    def test_hedef_cakisirsa_hata(self) -> None:
        from yolharitasi.hata import YhHata

        self.not_yaz("alanlar/UI-UX/Diger.md", '---\ntur: alan\nkategori: "[[UI-UX]]"\nkod: UI-DGR\n---\n# Diğer\n')
        with self.assertRaises(YhHata):
            adlandir.tekil(self.ayar, "Ajanlar ekranı", "Diger")
        self.assertTrue((self.kok / "yol-haritasi/alanlar/UI-UX/Ajanlar ekranı.md").is_file())  # hiçbir şey taşınmadı

    def test_devam_notu_amacli_ad_alir(self) -> None:
        adlandir.uygula(self.ayar, adlandir.toplu_plan(self.ayar))
        h = self.harita()
        n = h.alan_bul("UI-AJN")
        with olay.harita_kilidi(self.ayar.durum_dizini):  # üretimde çağıran (_ekle_kilitsiz) kilidi tutar
            yeni = islem._devam_notu(h, n, 10**9)  # dolu sayılsın: yeni parça açılır
        hat, parca, amac = adlandir.ayir(yeni.yol.stem)
        self.assertEqual((hat, parca), ("Ajanlar ekranı", 2))
        self.assertTrue(amac)
        self.assertEqual(adlandir.ayir(n.yol.stem)[:2], ("Ajanlar ekranı", 1))
