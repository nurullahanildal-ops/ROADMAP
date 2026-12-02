"""Aynı alıntılı bulgu tek düzeltme maddesi; kaynak düzelmeden kapanmaz (MOT-BAS-74, K-0202)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import islem, sorgu, sorgu_uygula
from yolharitasi.hata import YhHata


class SorguBirlestirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.kaynak = self.kok / "belge.md"
        self.kaynak.write_text("baş\nBE-SES-2 gerçek projede denendi\nson\n", encoding="utf-8", newline="\n")

    def cevapla(self, ozet: str, kanit: str = "belge.md:2") -> str:
        bul = sorgu.oku(self.ayar).get("bulgular", [])
        b = {"gecis": "E", "onem": "ORTA", "ozet": ozet, "kanit": kanit, "mercek": "varsayim"}
        sorgu.yaz(self.ayar, {"bulgular": [*bul, b]})
        return sorgu.calistir(self.ayar, self.harita(), "uygula", cevaplar=[f"{sorgu_uygula.bulgu_no(b)}=özeti düzelt"])

    def duzeltmeler(self) -> list:
        return [m for m in self.harita().maddeler.values() if m.baslik.startswith(sorgu_uygula.ONEK)]

    def test_alinti_izi_bosluga_duyarsiz_icerige_duyarli(self) -> None:
        iz = sorgu_uygula.alinti_izi(self.ayar, "belge.md:2")
        self.assertRegex(iz, r"^belge\.md:2#[0-9a-f]{8}$")
        self.assertEqual(sorgu_uygula.alinti_izi(self.ayar, "belge.md"), "")
        self.assertEqual(sorgu_uygula.alinti_izi(self.ayar, "yok.md:1"), "")
        self.kaynak.write_text("yeni\nbaş\nBE-SES-2  gerçek projede   denendi\n", encoding="utf-8", newline="\n")
        self.assertTrue(sorgu_uygula.alinti_duruyor(self.ayar, iz))  # satır kaydı, boşluk değişti: aynı
        self.kaynak.write_text("BE-SES-2 yalnız yapay testte denendi\n", encoding="utf-8", newline="\n")
        self.assertFalse(sorgu_uygula.alinti_duruyor(self.ayar, iz))

    def test_ayni_alinti_tek_madde(self) -> None:
        self.cevapla("BE-SES-2 kanıtı yapay: gerçek deneme yok")
        m = self.cevapla("BE-SES-2 özeti gerçek projede denendi diyor ama kanıt sahte veri")
        d = self.duzeltmeler()
        self.assertEqual(len(d), 1)
        self.assertIn("birleşti", m)
        self.assertTrue(str(d[0].deger("alinti")).startswith("belge.md:2#"))

    def test_baska_alinti_ayri_madde(self) -> None:
        (self.kok / "diger.md").write_text("BE-SES-2 başka sorun\n", encoding="utf-8", newline="\n")
        self.cevapla("BE-SES-2 kanıtı yapay")
        self.cevapla("BE-SES-2 başka sorun", kanit="diger.md:1")
        self.assertEqual(len(self.duzeltmeler()), 2)

    def test_kaynak_duzelmeden_kapanmaz_sonra_kapanir(self) -> None:
        self.cevapla("BE-SES-2 kanıtı yapay")
        d = self.duzeltmeler()[0]
        with self.assertRaises(YhHata) as e:
            islem.bitti(self.ayar, d.id, "test 1/1")
        self.assertIn("kaynak satır değişmedi", str(e.exception))
        self.kaynak.write_text("baş\nBE-SES-2 yalnız yapay testte denendi\nson\n", encoding="utf-8", newline="\n")
        islem.bitti(self.ayar, d.id, "test 1/1")
        self.assertEqual(self.harita().madde(d.id).kutu, "x")

    def test_yeniden_taramada_bulgu_yoksa_kapanir(self) -> None:
        self.cevapla("BE-SES-2 kanıtı yapay")
        d = self.duzeltmeler()[0]
        sorgu.yaz(self.ayar, {"bulgular": []})  # yeniden tarama bulguyu çıkarmadı
        islem.bitti(self.ayar, d.id, "test 1/1")
        self.assertEqual(self.harita().madde(d.id).kutu, "x")

    def test_kapanan_madde_bulgu_donunce_yeniden_acilir(self) -> None:
        self.cevapla("BE-SES-2 kanıtı yapay")
        d = self.duzeltmeler()[0]
        sorgu.yaz(self.ayar, {"bulgular": []})
        islem.bitti(self.ayar, d.id, "test 1/1")
        m = self.cevapla("BE-SES-2 kanıtı hâlâ yapay, özet aynı")
        d2 = self.duzeltmeler()
        self.assertEqual(len(d2), 1)
        self.assertIn("yeniden açıldı", m)
        self.assertEqual(d2[0].kutu, " ")
        self.assertIn("K-0202", str(d2[0].deger("yeniden")))

    def test_alintisiz_eski_madde_baslikla_birlesir(self) -> None:
        alan = self.harita().madde("be-ses-2").alan.kod
        islem.ekle(self.ayar, alan, "Sorgu düzeltmesi: BE-SES-2 kanıtı yapay gerçek deneme yok", bulundu="be-ses-2")
        self.cevapla("BE-SES-2 kanıtı yapay gerçek deneme yok")
        self.assertEqual(len(self.duzeltmeler()), 1)
