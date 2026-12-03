"""MOT-SRG-11a (F-0047): varsayım kaydı; ekle / sonuc komutları, kanıtsız sonuç durum değiştirmez."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, olay, varsayim


class VarsayimTesti(KasaTesti):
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

    def kayit(self) -> dict[str, dict[str, object]]:
        ham = json.loads((self.ayar.durum_dizini / varsayim.DOSYA).read_text(encoding="utf-8"))
        return {g["id"]: g for g in ham["varsayimlar"]}

    def test_ekle_kimlik_acik_durum_ve_kayit_durum_dizininde(self) -> None:
        v, yeni = varsayim.ekle(self.ayar, "Kullanıcı  tek makinede çalışır", "iki makinede kur, dene", ["K-0012"])
        self.assertTrue(yeni)
        self.assertEqual((v.id, v.durum, v.metin, v.dayanan), ("V-0001", "acik", "Kullanıcı tek makinede çalışır", ["K-0012"]))
        self.assertEqual(self.kayit()["V-0001"]["test"], "iki makinede kur, dene")
        self.assertIn("varsayim_ekle", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])
        b, _ = varsayim.ekle(self.ayar, "Disk yeterli", "df", ["MOT-SRG-11a"])
        self.assertEqual(b.id, "V-0002")

    def test_ayni_acik_varsayim_cogalmaz_dayanan_birlesir(self) -> None:
        a, _ = varsayim.ekle(self.ayar, "Ağ hep açık", "fişi çek", ["K-0001"])
        b, yeni = varsayim.ekle(self.ayar, "AĞ  hep açık", "fişi çek", ["K-0002", "K-0001"])
        self.assertFalse(yeni)
        self.assertEqual(a.id, b.id)
        self.assertEqual(self.kayit()[a.id]["dayanan"], ["K-0001", "K-0002"])

    def test_ekle_testsiz_ya_da_bozuk_dayanan_reddedilir(self) -> None:
        with self.assertRaises(varsayim.VarsayimHatasi):
            varsayim.ekle(self.ayar, "x", "")
        with self.assertRaises(varsayim.VarsayimHatasi):
            varsayim.ekle(self.ayar, "", "t")
        with self.assertRaises(varsayim.VarsayimHatasi):
            varsayim.ekle(self.ayar, "x", "t", ["bir karar"])
        self.assertEqual(varsayim.liste(self.ayar), [])

    def test_kanitsiz_sonuc_durum_degistirmez(self) -> None:
        v, _ = varsayim.ekle(self.ayar, "Önbellek tutarlı", "iki yazıcı koş")
        for bos in ("", "   ", "…", "...", "-", "yok", "?!"):
            with self.subTest(kanit=bos), self.assertRaises(varsayim.VarsayimHatasi):
                varsayim.sonuc(self.ayar, v.id, "curudu", bos)
        g = self.kayit()[v.id]
        self.assertEqual((g["durum"], g["kanit"]), ("acik", ""))
        self.assertNotIn("varsayim_sonuc", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])

    def test_kanitli_sonuc_ve_dogrulanan_sonradan_curur(self) -> None:
        v, _ = varsayim.ekle(self.ayar, "Önbellek tutarlı", "iki yazıcı koş", ["K-0003"])
        d = varsayim.sonuc(self.ayar, "v-0001", "doğrulandı", "test 3/3 tests/test_onbellek.py")
        self.assertEqual((d.durum, d.kanit), ("dogrulandi", "test 3/3 tests/test_onbellek.py"))
        with self.assertRaises(varsayim.VarsayimHatasi):  # aynı sonuç yeniden yazılmaz
            varsayim.sonuc(self.ayar, v.id, "dogrulandi", "yine")
        c = varsayim.sonuc(self.ayar, v.id, "çürüdü", "ölçüm: iki yazıcıda 4/10 çakışma")
        self.assertEqual(c.durum, "curudu")
        self.assertEqual(c.gecmis[0]["durum"], "dogrulandi")
        olaylar = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "varsayim_sonuc"]
        self.assertEqual(olaylar[-1]["dayanan"], ["K-0003"])
        with self.assertRaises(varsayim.VarsayimHatasi):
            varsayim.sonuc(self.ayar, v.id, "acik", "x")  # açık sonuç değil
        with self.assertRaises(varsayim.VarsayimHatasi):
            varsayim.sonuc(self.ayar, "V-0099", "curudu", "x")

    def test_cli_ekle_sonuc_liste(self) -> None:
        kod, cikti = self.yh("varsayim", "ekle", "Kişi gece uyur", "--test", "olay saatlerine bak", "--dayanan", "K-0007")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("varsayım eklendi: V-0001 [açık] Kişi gece uyur", cikti)
        kod, cikti = self.yh("varsayim", "sonuc", "V-0001", "curudu")
        self.assertEqual(kod, 1)
        self.assertIn("kanıtsız sonuç yazılmaz", cikti)
        self.assertEqual(self.kayit()["V-0001"]["durum"], "acik")
        kod, cikti = self.yh("varsayim", "sonuc", "V-0001", "curudu", "--kanit", "olaylar.jsonl: 03:00 komutları")
        self.assertEqual(kod, 0, cikti)
        self.assertIn("[çürüdü]", cikti)
        kod, cikti = self.yh("varsayim", "liste")
        self.assertEqual(kod, 0)
        self.assertIn("V-0001 [çürüdü] Kişi gece uyur · test: olay saatlerine bak · dayanan K-0007", cikti)
        kod, cikti = self.yh("varsayim", "ekle", "Testsiz")
        self.assertEqual(kod, 1)
        self.assertIn("en ucuz test gerekir", cikti)


if __name__ == "__main__":
    unittest.main()
