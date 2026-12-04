"""MOT-KOS-105a: şerit simülasyonu uzak yuvaları gösterir; ikinci ajan için makine denetimi."""

from __future__ import annotations

import unittest
from dataclasses import replace
from unittest import mock

from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import ikinci, makine, serit
from yolharitasi.hata import YhHata
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")


class UzakGorunumTesti(GitKasa):
    def makineler(self, *m: Makine) -> None:
        y = mock.patch.object(makine, "yukle", return_value={x.ad: x for x in m})
        y.start()
        self.addCleanup(y.stop)

    def test_ozellik_kapaliyken_yuva_satiri_yok(self) -> None:
        self.makineler()
        self.assertNotIn("yuvalar:", serit.calistir(self.a, tavan=2))

    def test_serit_uzak_yuvayi_ve_is_sayisini_gosterir(self) -> None:
        self.ekle("motor/zz_a.py")
        self.ekle("motor/zz_b.py")
        self.makineler(M)
        s, _ = serit.hesapla_kapsam(self.a, self.harita(), tavan=2)
        n = [sum(1 for y in s.yerlesim if y.serit == k) for k in (0, 1)]
        self.assertIn(f"\nyuvalar: 1 yerel ({n[0]} iş) · 2 ikinci ({n[1]} iş)\n", serit.metin(s))

    def test_tavan_disinda_kalan_uzak_yuva_soylenir(self) -> None:
        self.makineler(replace(M, yuva=2))
        cikti = serit.calistir(self.a, tavan=2)
        self.assertIn("2 ikinci", cikti)
        self.assertIn("tavan dışı: 3 ikinci", cikti)

    def test_bozuk_makine_ayari_simulasyonu_dusurmez(self) -> None:
        y = mock.patch.object(makine, "yukle", side_effect=YhHata("bozuk"))
        y.start()
        self.addCleanup(y.stop)
        self.assertNotIn("yuvalar:", serit.calistir(self.a))

    def test_makine_engeli(self) -> None:
        kod = self.ekle("motor/zz_a.py")
        self.makineler(M, replace(M, ad="diskiz", cikti=""))
        self.assertEqual(ikinci.makine_engeli(self.a, kod, "ikinci"), "")
        self.assertIn("makine açık değil: yok", ikinci.makine_engeli(self.a, kod, "yok"))
        self.assertIn("`cikti` klasörü yok", ikinci.makine_engeli(self.a, kod, "diskiz"))


if __name__ == "__main__":
    unittest.main()
