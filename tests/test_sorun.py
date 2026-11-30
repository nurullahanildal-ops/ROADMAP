from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem
from yolharitasi.hata import YhHata
from yolharitasi.sira import imlec


class SorunTesti(KasaTesti):
    def test_engel_cozum_geri_acma(self) -> None:
        islem.basla(self.ayar, "be-ses-2")
        r = islem.sorun(self.ayar, "be-ses-2", "WebSocket kopuyor", "engel", cozum="yeni")
        self.assertEqual(r["sorun"], "S-0001")
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.kutu, "!")
        cozum = h.madde("be-ses-6")
        self.assertEqual(cozum.baslik, "Çözüm: WebSocket kopuyor")
        self.assertEqual(cozum.deger("oncelik"), "P0")
        self.assertIn("be-ses-6", m.bagimli)
        i = imlec(h)
        assert i is not None
        self.assertEqual(i.id, "be-ses-6", "imleç çözüme geçer")
        self.assertEqual(h.sorunlar["S-0001"].durum, "acik")

        r2 = islem.bitti(self.ayar, "be-ses-6", "test 3/3")
        self.assertEqual(r2["kapanan_sorun"], ["S-0001"])
        h = self.harita()
        self.assertEqual(h.madde("be-ses-2").kutu, " ", "madde geri açıldı")
        self.assertEqual(h.sorunlar["S-0001"].durum, "kapali")
        i = imlec(h)
        assert i is not None
        self.assertEqual(i.id, "be-ses-2")

    def test_mevcut_madde_cozum(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "önce liste", "engel", cozum="ui-ajn-2b")
        h = self.harita()
        self.assertEqual(h.madde("ui-ajn-2b").deger("oncelik"), "P0")
        self.assertIn("ui-ajn-2b", h.madde("be-ses-2").bagimli)

    def test_hata_turu(self) -> None:
        with self.assertRaises(YhHata):
            islem.sorun(self.ayar, "be-ses-2", "açık maddede gerileme olmaz", "hata")
        r = islem.sorun(self.ayar, "be-ses-1", "kayıt yine bozuldu", "hata")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-1").kutu, "x", "biten madde [x] kalır")
        self.assertEqual(r["cozum"], "BE-SES-6")
        i = imlec(h)
        assert i is not None
        self.assertEqual(i.id, "be-ses-6")

    def test_karar_ve_dis(self) -> None:
        islem.sorun(self.ayar, "ui-ajn-2b", "liste kaç gün?", "karar")
        islem.sorun(self.ayar, "be-ses-2", "Gözlük şarjı bitti", "dis", bekle="şarj")
        h = self.harita()
        self.assertEqual((h.madde("ui-ajn-2b").kutu, h.madde("ui-ajn-2b").deger("soru")), ("?", "liste kaç gün?"))
        self.assertEqual((h.madde("be-ses-2").kutu, h.madde("be-ses-2").deger("bekle")), ("!", "şarj"))
        islem.kapat(self.ayar, "S-0002", "şarj oldu")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        islem.kapat(self.ayar, "s-0001", "7 gün")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, " ")
        with self.assertRaisesRegex(YhHata, "zaten"):
            islem.kapat(self.ayar, "S-0001")

    def test_ayni_etiket_ders_ister(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "kopma 1", "dis", etiket="ws-kopma")
        islem.kapat(self.ayar, "S-0001")
        islem.sorun(self.ayar, "be-ses-2", "kopma 2", "dis", etiket="ws-kopma")
        with self.assertRaisesRegex(YhHata, "ders notu"):
            islem.kapat(self.ayar, "S-0002")
        ders = self.kok / "ders.md"
        ders.write_text("# ders\n", encoding="utf-8")
        islem.kapat(self.ayar, "S-0002", ders=str(ders))
        self.assertEqual(self.harita().sorunlar["S-0002"].durum, "kapali")

    def test_cozum_bitmeden_kapatilamaz(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "x", "engel", cozum="yeni")
        with self.assertRaisesRegex(YhHata, "çözüm maddesi bitmedi"):
            islem.kapat(self.ayar, "S-0001")


if __name__ == "__main__":
    unittest.main()
