from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, istek, kos, olay


class IstekTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        for ad in ("YH_KOS_SURUCU", "YH_KUYRUK_UYGULA"):
            os.environ.pop(ad, None)

    def yh(self, *argv: str) -> tuple[int, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *argv])
        return kod, cikti.getvalue() + hata.getvalue()

    def test_istek_kuyrukta_baslar_ve_dosyaya_yazilir(self) -> None:
        i, yeni = istek.ekle(self.ayar, "hata", "BE-SES-1", "ret: kanıt dosyası yok")
        self.assertTrue(yeni)
        self.assertEqual((i.id, i.durum, i.tur), ("I-0001", "kuyrukta", "hata"))
        self.assertTrue((self.ayar.durum_dizini / "istekler" / "I-0001.json").is_file())
        self.assertIn("istek_ekle", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])

    def test_ayni_hedef_ikinci_tiklamada_cogalmaz(self) -> None:
        a, _ = istek.ekle(self.ayar, "sorun", "S-1")
        b, yeni = istek.ekle(self.ayar, "sorun", "S-1")
        self.assertFalse(yeni)
        self.assertEqual(a.id, b.id)
        c, yeni = istek.ekle(self.ayar, "soru", "S-1")
        self.assertTrue(yeni)
        self.assertEqual(c.id, "I-0002")

    def test_cozulen_istek_yenisine_yer_acar(self) -> None:
        a, _ = istek.ekle(self.ayar, "hata", "X")
        istek.durum_ata(self.ayar, a.id, "çözüldü", kanit="test geçti")
        b, yeni = istek.ekle(self.ayar, "hata", "X")
        self.assertTrue(yeni)
        self.assertNotEqual(a.id, b.id)

    def test_durum_gecisi_ve_cozuldu_kanit_ister(self) -> None:
        a, _ = istek.ekle(self.ayar, "hata", "X")
        self.assertEqual(istek.durum_ata(self.ayar, a.id, "yapılıyor", madde="MOT-1").madde, "MOT-1")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, a.id, "çözüldü")
        i = istek.durum_ata(self.ayar, a.id, "çözüldü", kanit="test geçti")
        self.assertEqual((i.durum, i.kanit), ("çözüldü", "test geçti"))
        self.assertEqual(istek.liste(self.ayar)[0].durum, "çözüldü")

    def test_gecersiz_girdi(self) -> None:
        with self.assertRaises(istek.IstekHatasi):
            istek.ekle(self.ayar, "dilek", "X")
        with self.assertRaises(istek.IstekHatasi):
            istek.ekle(self.ayar, "hata", "  ")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, "I-9999", "yapılıyor")
        with self.assertRaises(istek.IstekHatasi):
            istek.durum_ata(self.ayar, "I-9999", "bitti")

    def test_komut_iste_ve_liste(self) -> None:
        kod, c = self.yh("iste", "hata", "BE-SES-1")
        self.assertEqual(kod, 0)
        self.assertIn("istek alındı: I-0001 [kuyrukta] hata BE-SES-1", c)
        self.assertIn("zaten açık", self.yh("iste", "hata", "BE-SES-1")[1])
        kod, c = self.yh("iste", "liste")
        self.assertIn("I-0001 [kuyrukta]", c)
        kod, c = self.yh("iste", "durum", "I-0001", "--yeni", "çözüldü")
        self.assertEqual(kod, 1)

    def test_surucu_canliyken_istek_kuyruga_girmez_dogrudan_yazilir(self) -> None:
        kos.canli_surucu(self.ayar, os.getpid())
        kod, c = self.yh("iste", "sorun", "S-1")
        self.assertEqual(kod, 0)
        self.assertIn("istek alındı", c)
        self.assertEqual(len(istek.liste(self.ayar)), 1)
        self.assertFalse((self.ayar.durum_dizini / "kuyruk").is_dir() and any((self.ayar.durum_dizini / "kuyruk").glob("*.json")))


if __name__ == "__main__":
    unittest.main()
