"""MOT-KOS-104e: uzak yuvada süre ve paralel tavanı ortak; ayrı hesapta limit o hesaptan; tavan nedeni ve şerit kota notu."""

from __future__ import annotations

import time
import unittest
from dataclasses import replace
from unittest import mock

from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import kos, makine, serit, uzak_yuva, yuva
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
AYRI = replace(M, hesap="uzakhesap")


class UzakKotaTesti(GitKasa):
    def makineler(self, *m: Makine) -> None:
        y = mock.patch.object(makine, "yukle", return_value={x.ad: x for x in m})
        y.start()
        self.addCleanup(y.stop)

    def doldur(self, etiket: str) -> None:
        simdi = time.time()
        kos.limit_yaz(self.a, {"five_hour": {"utilization": 100, "resetsAt": simdi + 3600}}, simdi, etiket)

    def test_ozellik_kapaliyken_not_yok(self) -> None:
        self.makineler()
        self.assertEqual(yuva.kota_notu(self.a), "")
        self.assertEqual(yuva.genislik_neden(self.a), yuva.genislik_taban(self.a))
        self.assertNotIn("kota:", serit.calistir(self.a))

    def test_ayni_hesapta_kota_artmaz_ve_tavan_ortak(self) -> None:
        taban = yuva.genislik(self.a)
        self.makineler(replace(M, yuva=3))
        n, neden = yuva.genislik_neden(self.a)
        self.assertEqual(n, taban)  # uzak makinenin yuvaları tavanı büyütmez
        self.assertIn("uzak ikinci: aynı hesap, kota artmaz", neden)

    def test_yerel_hesabi_adiyla_veren_makine_de_ayni_hesap(self) -> None:
        self.makineler(replace(M, hesap=kos.hesap_etiketi()))
        self.assertIn("aynı hesap", yuva.kota_notu(self.a))

    def test_ayri_hesabin_limiti_o_hesaptan(self) -> None:
        self.makineler(AYRI)
        self.assertIn("limit o hesaptan", yuva.kota_notu(self.a))
        self.doldur(uzak_yuva.hesap_etiketi(AYRI))
        self.assertIn("limiti dolu, yuva yerelde", yuva.kota_notu(self.a))
        self.assertIsNone(kos.limit_doldu(self.a, time.time()))

    def test_serit_kota_satiri_elle_tavanda_da(self) -> None:
        self.ekle("motor/zz_a.py")
        self.makineler(M)
        for tavan in (None, 2):
            cikti = serit.calistir(self.a, tavan=tavan)
            self.assertIn("\nkota: uzak ikinci: aynı hesap, kota artmaz", cikti)
            self.assertEqual(cikti.count("kota artmaz"), 1)

    def test_uzun_tavan_nedeni_notu_kirpmaz(self) -> None:
        self.makineler(M)
        yuva.ozet_yaz(self.a, 2, f"{'x' * 200} · {yuva.kota_notu(self.a)}", 1)
        ozet = yuva.ozet(self.a)
        self.assertTrue(ozet.endswith("uzak ikinci: aynı hesap, kota artmaz"), ozet)
        self.assertEqual(ozet.count("kota artmaz"), 1)


if __name__ == "__main__":
    unittest.main()
