"""MOT-BAS-37a: sorun türü `guvenlik` + ciddiyet; kritik engel + P0, öteki yalnız kayıt."""

from __future__ import annotations

import contextlib
import io
import unittest

from tests.ornek import KasaTesti
from yolharitasi import cli, islem, olay
from yolharitasi.hata import YhHata
from yolharitasi.sira import imlec


class GuvenlikSorunTesti(KasaTesti):
    def test_kritik_engel_ve_p0(self) -> None:
        r = islem.sorun(self.ayar, "be-ses-2", "API anahtarı depoda açık", "guvenlik", ciddiyet="kritik")
        self.assertEqual((r["ciddiyet"], r["oncelik"]), ("kritik", "P0"))
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.kutu, "!", "kritik açık işi durdurur")
        cozum = h.madde("be-ses-6")
        self.assertEqual(cozum.deger("oncelik"), "P0")
        self.assertIn("be-ses-6", m.bagimli)
        i = imlec(h)
        assert i is not None
        self.assertEqual(i.id, "be-ses-6", "kritik açığın çözümü öne geçer")
        s = h.sorunlar["S-0001"]
        self.assertEqual((s.tur, s.ciddiyet, s.cozum), ("guvenlik", "kritik", "be-ses-6"))
        son = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "sorun"][-1]
        self.assertEqual((son["tur"], son["ciddiyet"]), ("guvenlik", "kritik"))

        islem.bitti(self.ayar, "be-ses-6", "test 2/2")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-2").kutu, " ", "çözüm bitince madde geri açılır")
        self.assertEqual(h.sorunlar["S-0001"].durum, "kapali")

    def test_oteki_ciddiyetler_yalniz_kayit(self) -> None:
        once = self.harita()
        i0 = imlec(once)
        sayi = len(once.maddeler)
        for c in ("yuksek", "orta", "dusuk"):
            r = islem.sorun(self.ayar, "be-ses-2", f"{c} açık", "guvenlik", ciddiyet=c)
            self.assertNotIn("cozum", r)
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.kutu, " ", "kayıt maddeyi durdurmaz")
        self.assertEqual(len(h.maddeler), sayi, "çözüm maddesi açılmaz")
        self.assertEqual(m.deger("sorun"), None)
        i = imlec(h)
        self.assertEqual(i.id if i else None, i0.id if i0 else None, "sıra değişmez")
        self.assertEqual(sorted(s.ciddiyet for s in h.sorunlar.values()), ["dusuk", "orta", "yuksek"])
        islem.kapat(self.ayar, "S-0001", "düzeldi")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")

    def test_oteki_cozum_istenirse_ciddiyet_onceligi_baglanmaz(self) -> None:
        r = islem.sorun(self.ayar, "be-ses-2", "zayıf parola kuralı", "guvenlik", cozum="yeni", ciddiyet="yüksek")
        self.assertEqual((r["ciddiyet"], r["oncelik"]), ("yuksek", "P1"))
        r2 = islem.sorun(self.ayar, "be-ses-2", "eski başlık", "guvenlik", cozum="yeni", ciddiyet="Düşük")
        self.assertEqual(r2["oncelik"], "P3")
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.kutu, " ")
        for x in (r, r2):
            self.assertNotIn(h.madde(x["cozum"]).id, m.bagimli, "kayıt türü maddeyi çözüme bağlamaz")

    def test_kritik_biten_maddede_kutu_kalir(self) -> None:
        r = islem.sorun(self.ayar, "be-ses-1", "biten işte açık", "guvenlik", ciddiyet="KRİTİK")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-1").kutu, "x", "biten madde [x] kalır")
        self.assertEqual(h.madde(r["cozum"]).deger("oncelik"), "P0")
        i = imlec(h)
        assert i is not None
        self.assertEqual(i.kod, r["cozum"])

    def test_kritik_acikken_baska_sorun_kapaninca_madde_engelli_kalir(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "Gözlük şarjı bitti", "dis", bekle="şarj")
        islem.sorun(self.ayar, "be-ses-2", "token sızıyor", "guvenlik", ciddiyet="kritik")
        islem.kapat(self.ayar, "S-0001", "şarj oldu")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "!", "kritik açık açıkken madde açılmaz")

    def test_hatali_girdi(self) -> None:
        with self.assertRaises(YhHata):
            islem.sorun(self.ayar, "be-ses-2", "ciddiyetsiz", "guvenlik")
        with self.assertRaises(YhHata):
            islem.sorun(self.ayar, "be-ses-2", "bilinmeyen", "guvenlik", ciddiyet="felaket")
        with self.assertRaises(YhHata):
            islem.sorun(self.ayar, "be-ses-2", "yanlış tür", "engel", ciddiyet="kritik")
        self.assertEqual(self.harita().sorunlar, {})

    def test_cli(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(
                ["--kok", str(self.kok), "sorun", "be-ses-2", "--baslik", "log'da parola", "--tur", "guvenlik",
                 "--ciddiyet", "orta"]
            )
        self.assertIn(kod, (0, None))
        self.assertIn("ciddiyet orta · yalnız kayıt", cikti.getvalue())
        self.assertEqual(self.harita().sorunlar["S-0001"].ciddiyet, "orta")


if __name__ == "__main__":
    unittest.main()
