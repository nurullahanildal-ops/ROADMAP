"""MOT-KOS-71b: sürücü yuva modeli."""

from __future__ import annotations

import os
import shutil
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, yuva


class YuvaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        self.m = [h.madde(k) for k in kimlikler]
        self.a = self.ayar  # tek nesne: ayar özelliği her çağrıda yenisini kurar
        self.a.ham.setdefault("kos", {})["paralel"] = 3

    def test_oturum_adi(self) -> None:
        self.assertEqual(yuva.oturum_adi(2), "yuva-2")
        self.assertEqual(yuva.yuva_no("yuva-2"), 2)
        self.assertIsNone(yuva.yuva_no("abc"))
        self.assertIsNone(yuva.yuva_no("yuva-x"))

    def test_canli_kayitta_yuva_listesi(self) -> None:
        t = [100.0]
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü", lambda: t[0])
        yuva.ac(self.a, 1, self.m[0], "opus", "high", "sürücü", lambda: t[0])
        yuva.arac(self.a, 1, "Bash", "pytest", lambda: 130.0)
        liste = yuva.liste(self.a)
        self.assertEqual([x["yuva"] for x in liste], [1, 2])
        self.assertEqual(liste[0]["oturum"], "yuva-1")
        self.assertEqual(liste[0]["adim"], 1)
        self.assertEqual(liste[1]["kod"], self.m[1].kod)
        # aynı madde sürerse başlangıç korunur
        t[0] = 200.0
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü", lambda: t[0])
        self.assertEqual(yuva.liste(self.a)[1]["baslangic"], 100.0)

    def test_durum_satirlari(self) -> None:
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü", lambda: 100.0)
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü", lambda: 100.0)
        yuva.arac(self.a, 2, "Edit", "", lambda: 150.0)
        s = yuva.satirlar(self.a, lambda: 190.0)
        self.assertEqual(len(s), 2)
        self.assertIn(f"yuva 1 · {self.m[0].kod}", s[0])
        self.assertIn("1 dk", s[0])
        self.assertTrue(s[1].endswith("Edit"))

    def test_kapat_yalniz_o_yuva(self) -> None:
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü")
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü")
        yuva.kapat(self.a, 1)
        self.assertEqual([x["yuva"] for x in yuva.liste(self.a)], [2])
        yuva.kapat(self.a, 2)
        self.assertEqual(yuva.liste(self.a), [])
        self.assertNotIn("yuvalar", kos.canli_oku(self.a))

    def test_canli_temizle_dolu_yuvada_dosyayi_silmez(self) -> None:
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü")
        kos.canli_temizle(self.a)
        self.assertEqual(len(yuva.liste(self.a)), 1)

    def test_durum_satiri_yuvalari_gosterir(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        yuva.ac(self.a, 1, self.m[0], "sonnet", "medium", "sürücü", lambda: 100.0)
        yuva.ac(self.a, 2, self.m[1], "sonnet", "medium", "sürücü", lambda: 100.0)
        s = kos.durum_satiri(self.a, lambda: 110.0)
        self.assertTrue(s.startswith(f"kos ▶ yuva 1 · {self.m[0].kod}"))
        self.assertIn(f" | yuva 2 · {self.m[1].kod}", s)
        self.assertIn("2 yuva", kos.canli_metni(self.a, lambda: 110.0))

    def test_paralel_1_eski_davranis(self) -> None:
        ayar = self.a
        ayar.ham["kos"]["paralel"] = 1
        self.assertEqual(yuva.genislik(ayar), 1)
        kos.canli_surucu(ayar, os.getpid(), lambda: 100.0)
        self.assertEqual(kos.durum_satiri(ayar, lambda: 110.0), "kos ▶ sürücü canlı · madde arası")
        self.assertEqual(kos.canli_metni(ayar, lambda: 110.0), "sürücü canlı · madde arası")
        self.assertNotIn("yuvalar", kos.canli_oku(ayar))
        kos.canli_madde(ayar, self.m[0], "sonnet", "medium", "sürücü", lambda: 100.0)
        self.assertTrue(kos.durum_satiri(ayar, lambda: 110.0).startswith(f"kos ▶ {self.m[0].kod}"))


if __name__ == "__main__":
    unittest.main()
