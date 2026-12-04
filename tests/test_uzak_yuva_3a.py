"""MOT-KOS-104a: uzak yuvanın oturum adı `<makine>-yuva-K`."""

from __future__ import annotations

import os
import shutil
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, olay, sahiplik, yuva


class AdTesti(unittest.TestCase):
    def test_yerel_ad_degismez(self) -> None:
        self.assertEqual(yuva.oturum_adi(2), "yuva-2")
        self.assertEqual(yuva.oturum_adi(2, ""), "yuva-2")
        self.assertEqual(yuva.yuva_no("yuva-2"), 2)
        self.assertEqual(yuva.yuva_makinesi("yuva-2"), "")

    def test_uzak_ad_gidis_donus(self) -> None:
        for makine in ("ikinci", "pc_2", "ev-pc", "a-yuva-1"):
            ad = yuva.oturum_adi(3, makine)
            self.assertEqual(ad, f"{makine}-yuva-3")
            self.assertEqual(yuva.yuva_no(ad), 3)
            self.assertEqual(yuva.yuva_makinesi(ad), makine)

    def test_yuva_adi_olmayan(self) -> None:
        for ad in ("", "abc", "yuva-", "yuva-x", "ikinci-yuva-", "ikinciyuva-1", "-yuva-1", "Ikinci-yuva-1", "a b-yuva-1"):
            self.assertIsNone(yuva.yuva_no(ad), ad)
            self.assertIsNone(yuva.yuva_makinesi(ad), ad)

    def test_gecersiz_makine_adi(self) -> None:
        for makine in ("İkinci", "a b", "-a", "a/b"):
            with self.assertRaises(ValueError):
                yuva.oturum_adi(1, makine)


class UzakYuvaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        self.m = [h.madde(k) for k in kimlikler]
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 3

    def test_canli_kayit(self) -> None:
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü")
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü", makine="ikinci")
        yerel, uzak = yuva.liste(self.a)
        self.assertEqual(yerel["oturum"], "yuva-1")
        self.assertNotIn("makine", yerel)
        self.assertEqual(uzak["oturum"], "ikinci-yuva-2")
        self.assertEqual(uzak["makine"], "ikinci")
        yuva.kapat(self.a, 2)
        self.assertEqual([x["yuva"] for x in yuva.liste(self.a)], [1])

    def test_cakisma_kurali_uzak_yuvada_ayni(self) -> None:
        h = self.harita()
        kimlikler = [islem.ekle(self.a, "BE-YUV", f"Dosyalı {i}", alanlar={"dosyalar": "ortak.py"}) for i in range(2)]
        ad = yuva.oturum_adi(1, "ikinci")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": ad}):
            islem.basla(self.a, kimlikler[0])
        h = self.harita()
        self.assertEqual(sahiplik.sahipler(olay.oku(self.a.durum_dizini))[h.madde(kimlikler[0]).id], ad)
        neden = sahiplik.engel(self.a, h, h.madde(kimlikler[1]), yuva.oturum_adi(2))
        self.assertIsNotNone(neden)
        self.assertIn("ortak.py", str(neden))


if __name__ == "__main__":
    unittest.main()
