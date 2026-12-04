"""MOT-KOS-105d: iki makineli koşu uçtan uca (sahte ssh = yerel süreç; ağ yok)."""

from __future__ import annotations

import unittest
from unittest import mock

from tests import test_uzak_yuva_3b as b
from yolharitasi import sahiplik, uzak_yuva

g = b.g


class UctanUcaTesti(b.UzakKosuTesti):
    # 3b'nin kendi sınamaları burada yeniden koşmasın
    test_bir_yerel_bir_uzak_is_birlesir = None  # type: ignore[assignment]
    test_kanitsiz_uzak_is_kapanmaz = None  # type: ignore[assignment]
    test_gizli_bilgi_uzaga_gitmez_is_yerelde_yurur = None  # type: ignore[assignment]

    def test_bir_yerel_bir_uzak_yuva_birlikte_is_yurutur(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        son = self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual(self.yerel, [1])  # yuva 1 yerelde
        kok = self.a.kok
        self.assertEqual((kok / "motor" / "zz_b.py").read_text(encoding="utf-8").strip(), "ikinci-yuva-2")
        self.assertEqual((kok / "motor" / "zz_a.py").read_text(encoding="utf-8").strip(), "yerel")

    def test_ayni_dosyali_iki_is_birlikte_baslamaz(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_a.py")
        h = self.harita()
        self.assertIn("aynı dosya", sahiplik.cakisma(h.madde(x), h.madde(y), paralel=True) or "")
        self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])
        # çakışan iş uzak yuvaya hiç verilmedi: ikisi de yerelde, art arda yürüdü
        self.assertEqual(len(self.yerel), 2)
        self.assertEqual(g(self.uzak, "branch", "--list", "yh/uzak/*"), "")
        self.assertNotIn("ikinci-yuva", (self.a.kok / "motor" / "zz_a.py").read_text(encoding="utf-8"))

    def test_durum_klasoru_yalniz_yerelde(self) -> None:
        self.ekle("motor/zz_a.py")
        self.ekle("motor/zz_b.py")
        self.sur()
        kok = self.a.kok
        self.assertTrue(self.a.durum_dizini.is_dir())  # yerel durum yazıldı
        self.assertFalse((kok / "yol-haritasi" / "_durum" / "uzak_iz.txt").exists())
        self.assertEqual(g(kok, "log", "--all", "--format=%H", "--", "yol-haritasi/_durum/uzak_iz.txt"), "")
        self.assertEqual(g(self.uzak, "ls-files", "yol-haritasi/_durum"), "")
        self.assertFalse((self.uzak / "yol-haritasi" / "_durum").exists())

    def test_ozellik_kapaliyken_uzak_yol_devreye_girmez(self) -> None:
        self.a.ham["kos"].pop("makineler")
        self.assertEqual(uzak_yuva.dagit(self.a), {})
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        with mock.patch.object(uzak_yuva, "calistir", side_effect=AssertionError("uzak yol açıldı")):
            self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])
        self.assertEqual(sorted(self.yerel), [1, 2])  # iki yuva da yerel
        self.assertEqual(self.olaylar("uzak_yerele"), [])
        self.assertEqual(g(self.uzak, "branch", "--list", "yh/uzak/*"), "")

    def test_gizlilik_gizli_dosya_uzaga_sizmaz(self) -> None:
        (self.a.kok / ".env").write_text("X=1\n", encoding="utf-8")
        g(self.a.kok, "add", "-f", ".env")
        g(self.a.kok, "commit", "-q", "-m", "env")
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        self.sur()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])
        self.assertTrue(self.olaylar("uzak_yerele"))  # kapı uzağı kapattı, iş yerelde yürüdü
        self.assertEqual(g(self.uzak, "branch", "--list", "yh/uzak/*"), "")
        self.assertEqual(g(self.uzak, "log", "--all", "--format=%H"), "")  # uzağa hiçbir commit gitmedi


if __name__ == "__main__":
    unittest.main()
