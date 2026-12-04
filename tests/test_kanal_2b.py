"""MOT-KOS-98b: `yh cevap Q-… "<metin>" --kanal telefon`: şık numarası, serbest metin, başka projenin kökü."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, kur
from yolharitasi import cli, kutu, suzgec
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


class KutuCevapTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name})
        p.start()
        self.addCleanup(p.stop)

    def _soru(self) -> dict:
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "be-ses-2", ["7 gün", "30 gün"], "30 gün")
        (k,) = kutu.bekleyenler()
        return k

    def test_sik_numarasi_metne_cevrilir(self) -> None:
        k = self._soru()
        self.assertEqual(kutu.coz(k, "2"), k["secenekler"][1])
        self.assertEqual(kutu.coz(k, k["secenekler"][0].upper()), k["secenekler"][0])

    def test_gecersiz_numara_ve_bos_hata(self) -> None:
        k = self._soru()
        with self.assertRaises(YhHata):
            kutu.coz(k, "3")
        with self.assertRaises(YhHata):
            kutu.coz(k, "  ")

    def test_serbest_metin_diger(self) -> None:
        k = self._soru()
        self.assertEqual(kutu.coz(k, "14 gün olsun"), "14 gün olsun")
        k["serbest"] = False
        with self.assertRaises(YhHata):
            kutu.coz(k, "14 gün olsun")

    def test_cevap_maddeyi_acar_kutuyu_kapatir(self) -> None:
        k = self._soru()
        r = suzgec.kutu_cevap(k["kimlik"], "1", "telefon")
        self.assertEqual(r["cevap"], k["secenekler"][0])
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        self.assertEqual(kutu.bekleyenler(), [])
        self.assertEqual(kutu.bul(k["kimlik"])["cevap"], k["secenekler"][0])

    def test_kapali_soru_ikinci_kez_cevaplanmaz(self) -> None:
        k = self._soru()
        suzgec.kutu_cevap(k["kimlik"], "1")
        with self.assertRaises(YhHata):
            suzgec.kutu_cevap(k["kimlik"], "2")

    def test_olmayan_kimlik_hata(self) -> None:
        with self.assertRaises(YhHata):
            suzgec.kutu_cevap("Q-0999", "1")

    def test_baska_projenin_sorusu_kendi_kokune_gider(self) -> None:
        k = self._soru()
        with tempfile.TemporaryDirectory() as d:
            diger = Path(d)
            kur(diger)
            # cwd başka projede: cevap yine sorunun kendi köküne yazılır
            with mock.patch.object(Path, "cwd", return_value=diger):
                suzgec.kutu_cevap(k["kimlik"], "serbest cevap")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")

    def test_madde_baska_yoldan_cevaplanmissa_kutu_yine_kapanir(self) -> None:
        k = self._soru()
        suzgec.cevap(self.ayar, "be-ses-2", "30 gün")
        suzgec.kutu_cevap(k["kimlik"], "1")
        self.assertEqual(kutu.bekleyenler(), [])

    def test_cli_kanal_telefon(self) -> None:
        k = self._soru()
        with mock.patch("sys.stdout"):
            kod = cli.main(["--kok", str(self.kok), "cevap", k["kimlik"], "2", "--kanal", "telefon"])
        self.assertEqual(kod, 0)
        self.assertEqual(kutu.bekleyenler(), [])
        self.assertIsInstance(Harita.yukle(self.ayar), Harita)


if __name__ == "__main__":
    unittest.main()
