"""MOT-KOS-105a: şerit ve kokpit verisi makine bilgisi; ikinci ajan düğmesi (SSH yuvası kaldırıldı: MOT-EKP-5a)."""

from __future__ import annotations

import json
import unittest
from dataclasses import replace
from unittest import mock

from tests.test_ikinci_dugme import EXT, NODE, node
from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import haritaveri, makine, serit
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

    def test_bozuk_makine_ayari_simulasyonu_dusurmez(self) -> None:
        y = mock.patch.object(makine, "yukle", side_effect=YhHata("bozuk"))
        y.start()
        self.addCleanup(y.stop)
        self.assertNotIn("yuvalar:", serit.calistir(self.a))

    def test_kokpit_verisi_makine_adlari(self) -> None:
        self.makineler(M, replace(M, ad="diskiz", cikti=""))
        self.assertEqual(haritaveri.serit(self.a, self.harita(), {})["makineler"], ["ikinci"])
        self.makineler()
        self.assertNotIn("makineler", haritaveri.serit(self.a, self.harita(), {}))

    @unittest.skipUnless(NODE, "node yok")
    def test_eklenti_makine_komutu(self) -> None:
        k = (
            "const e=require(process.argv[1]),c=JSON.parse(process.argv[2]);process.stdout.write(JSON.stringify("
            "[e.ikinciKomutu('K',c),e.ikinciKarar(c,JSON.stringify({kod:c.kod,red:[],uyari:[],cikis:0,metin:'tamam'})).ok]))"
        )
        komut, ok = json.loads(node(k, str(EXT), '{"kod":"A-1"}'))
        self.assertEqual(komut[-3:], ["A-1", "--kos", "--json"])
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
