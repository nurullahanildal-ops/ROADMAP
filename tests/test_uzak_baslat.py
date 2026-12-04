"""Kokpit "Laptopta başlat" (`yh kos uzak`): boşta, çakışmasız iş koşunun uzak yuvasına ayrılır; yerel yuva onu geçer."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ikinci, islem, kos, makine, olay, sahiplik, yuva
from yolharitasi.makine import Makine

M = Makine(ad="laptop", ssh="laptop", kok="C:/p", cikti="C:/cikti")


class UzakBaslatTesti(KasaTesti):
    def ac(self, *m: Makine, genislik: int = 2) -> None:
        for y in (
            mock.patch.object(makine, "yukle", return_value={x.ad: x for x in m}),
            mock.patch.object(makine, "acik_adlar", return_value=tuple(x.ad for x in m)),
            mock.patch.object(yuva, "genislik_taban", return_value=(genislik, "test")),
        ):
            y.start()
            self.addCleanup(y.stop)

    def devret(self, cagri: list[str], yanit: str = "DEVREDİLDİ pid 1"):
        def f(ayar: object, kip: str = "") -> str:
            cagri.append(kip)
            return yanit
        return f

    def test_makine_kapaliysa_red(self) -> None:
        self.ac()
        cikis, yazi, _ = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        self.assertEqual(cikis, 1)
        self.assertIn("makineler", yazi)

    def test_yuvasiz_makineye_is_ayrilmaz(self) -> None:
        """yuva = 0 (yalnız test makinesi): iş ayrılmaz, koşu başlamaz; sürücü o makineye yuva açmaz."""
        self.ac(Makine(ad="laptop", ssh="laptop", kok="C:/p", cikti="C:/cikti", yuva=0))
        cagri: list[str] = []
        cikis, yazi, r = ikinci.uzak_baslat(self.ayar, devret=self.devret(cagri))
        self.assertEqual(cikis, 1)
        self.assertIn("yuva = 0", yazi)
        self.assertEqual(cagri, [])
        self.assertEqual(ikinci.uzak_ayrilanlar(self.ayar), {})

    def test_tek_ajanli_kosuda_red(self) -> None:
        self.ac(M, genislik=1)
        cagri: list[str] = []
        cikis, yazi, _ = ikinci.uzak_baslat(self.ayar, devret=self.devret(cagri))
        self.assertEqual(cikis, 1)
        self.assertIn("tek ajanlı", yazi)
        self.assertEqual(cagri, [])

    def test_bosta_isi_secer_ayirir_ve_kosuyu_baslatir(self) -> None:
        self.ac(M)
        cagri: list[str] = []
        cikis, yazi, r = ikinci.uzak_baslat(self.ayar, devret=self.devret(cagri))
        self.assertEqual(cikis, 0, yazi)
        self.assertEqual(cagri, ["kos"])
        kod = r["ilk"]
        m = self.harita().madde(kod)
        self.assertEqual(m.kutu, " ")
        self.assertEqual(m.alanlar.get("makine"), ["laptop"])
        self.assertEqual(ikinci.uzak_ayrilanlar(self.ayar), {m.id: "laptop"})
        self.assertIn("laptop makinesine ayrıldı", yazi)

    def test_yerel_yuva_ayrilan_isi_gecer_uzak_yuva_alir(self) -> None:
        self.ac(M)
        cikis, yazi, r = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        self.assertEqual(cikis, 0, yazi)
        h = self.harita()
        m = h.madde(r["ilk"])
        self.assertIn("ayrıldı", sahiplik.engel(self.ayar, h, m, oturum=yuva.oturum_adi(1)) or "")
        self.assertIsNone(sahiplik.engel(self.ayar, h, m, oturum=yuva.oturum_adi(2, "laptop")))
        yerel, _ = sahiplik.sec(self.ayar, h, otomatik=True, oturum=yuva.oturum_adi(1))
        uzak, _ = sahiplik.sec(self.ayar, h, otomatik=True, oturum=yuva.oturum_adi(2, "laptop"))
        self.assertNotEqual(yerel.id if yerel else None, m.id)
        self.assertEqual(uzak.id if uzak else None, m.id, "öne alınan ayrılmış iş uzak yuvanın ilk işi")

    def test_makine_kapaninca_ya_da_yerele_dusunce_ayirma_duser(self) -> None:
        self.ac(M)
        _, _, r = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        mid = self.harita().madde(r["ilk"]).id
        with mock.patch.object(makine, "acik_adlar", return_value=()):
            self.assertEqual(ikinci.uzak_ayrilanlar(self.ayar), {})
        olay.yaz(self.ayar.durum_dizini, "uzak_yerele", id=mid, makine="laptop", neden="test")
        self.assertEqual(ikinci.uzak_ayrilanlar(self.ayar), {})

    def test_canli_isle_cakisan_secilmez(self) -> None:
        self.ac(M)
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        _, yazi, r = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        if r.get("ilk"):
            d = ikinci.denetle(self.harita(), r["ilk"], self.ayar)
            self.assertEqual((d["red"], d["uyari"]), ([], []), yazi)

    def test_ayni_is_iki_kez_ayrilmaz(self) -> None:
        self.ac(M)
        _, _, r1 = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        cikis, yazi, r2 = ikinci.uzak_baslat(self.ayar, devret=self.devret([]))
        if cikis == 0:
            self.assertNotEqual(r1["ilk"], r2["ilk"])
        else:
            self.assertIn("boşta, çakışmasız iş yok", yazi)

    def test_ajan_baslat_makineyle_ayirir(self) -> None:
        self.ac(M)
        cikis, yazi, _ = ikinci.kosa_ver(self.ayar, "ui-ajn-2b", makine_adi="laptop", devret=self.devret([]))
        self.assertEqual(cikis, 0, yazi)
        self.assertEqual(ikinci.uzak_ayrilanlar(self.ayar), {"ui-ajn-2b": "laptop"})

    def test_cli_json(self) -> None:
        from yolharitasi import cli

        self.ac(M)
        with mock.patch.object(kos, "devret", self.devret([])):
            b = io.StringIO()
            with redirect_stdout(b):
                rc = cli.main(["--kok", str(self.kok), "kos", "uzak", "--makine", "laptop", "--json"])
        o = json.loads(b.getvalue().strip().splitlines()[-1])
        self.assertEqual((rc, o["cikis"], o["makine"]), (0, 0, "laptop"), o)


if __name__ == "__main__":
    unittest.main()
