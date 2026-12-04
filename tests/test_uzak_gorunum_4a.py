"""MOT-KOS-105a: şerit simülasyonu uzak yuvaları gösterir; ikinci ajan için makine denetimi."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.test_ikinci_dugme import EXT, NODE, node
from tests.test_paralel_guvence_78 import GitKasa
from yolharitasi import cli, haritaveri, ikinci, makine, serit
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

    def test_makineye_ver_yazar_ve_acik_birakir(self) -> None:
        kod = self.ekle("motor/zz_a.py")
        self.makineler(M, replace(M, ad="diger"))
        for ad in ("ikinci", "diger"):  # ikinci seçim eski atamayı değiştirir
            cikis, yazi, _ = ikinci.makineye_ver(self.a, kod, ad)
            self.assertEqual(cikis, 0, yazi)
            m = self.harita().madde(kod)
            self.assertEqual((m.kutu, m.alanlar.get("makine")), (" ", [ad]))

    def test_makineye_ver_red_yazmaz(self) -> None:
        kod = self.ekle("motor/zz_a.py")
        self.makineler(M)
        cikis, yazi, _ = ikinci.makineye_ver(self.a, kod, "yok")
        self.assertEqual(cikis, 1)
        self.assertTrue(yazi.startswith("RED: makine açık değil"), yazi)
        self.assertNotIn("makine", self.harita().madde(kod).alanlar)

    def test_cli_makine(self) -> None:
        kod = self.ekle("motor/zz_a.py")
        self.makineler(M)
        kok = ["--kok", str(self.kok), "ikinci", kod, "--makine"]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main([*kok, "ikinci", "--denetle", "--json"]), 0)
            self.assertNotIn("makine", self.harita().madde(kod).alanlar, "denetim yazmaz")
            self.assertEqual(cli.main([*kok, "yok"]), 1)
            self.assertEqual(cli.main([*kok, "ikinci"]), 0)
        self.assertEqual(self.harita().madde(kod).alanlar.get("makine"), ["ikinci"])

    def test_kokpit_verisi_makine_adlari(self) -> None:
        self.makineler(M, replace(M, ad="diskiz", cikti=""))
        self.assertEqual(haritaveri.serit(self.a, self.harita(), {})["makineler"], ["ikinci"])
        self.makineler()
        self.assertNotIn("makineler", haritaveri.serit(self.a, self.harita(), {}))

    def test_sayfa_secim_baglantisi(self) -> None:
        depo = Path(__file__).resolve().parent.parent
        self.assertIn("ikincimakine", (depo / "harita" / "kokpit.js").read_text(encoding="utf-8"))
        self.assertIn('querySelector(".ikincimakine")', (depo / "harita" / "harita.html").read_text(encoding="utf-8"))

    @unittest.skipUnless(NODE, "node yok")
    def test_eklenti_makine_komutu(self) -> None:
        k = (
            "const e=require(process.argv[1]),c=JSON.parse(process.argv[2]);process.stdout.write(JSON.stringify("
            "[e.ikinciDenetimKomutu('K',c),e.ikinciKarar(c,JSON.stringify({kod:c.kod,red:[],uyari:[]})).metin]))"
        )
        komut, yazi = json.loads(node(k, str(EXT), '{"kod":"A-1","makine":"ikinci"}'))
        self.assertEqual(komut[-5:], ["A-1", "--makine", "ikinci", "--denetle", "--json"])
        self.assertEqual(yazi, 'claude "/yh-ikinci A-1 --makine ikinci"')
        self.assertIsNone(json.loads(node(k, str(EXT), '{"kod":"A-1","makine":"x; rm"}'))[0])


if __name__ == "__main__":
    unittest.main()
