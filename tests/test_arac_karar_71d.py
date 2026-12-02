"""MOT-BAS-71d: karar kuralı (K-0194): gerekli → koru; gerekli değil ve kullanılmıyor → kapat; belirsiz → koru."""

from __future__ import annotations

import unittest
from pathlib import Path

from yolharitasi import arac_karar as ak
from yolharitasi.arac_envanter import Kalem
from yolharitasi.arac_sinyal import Profil

K = Path("x")
PY = Profil(dosyalar={"pyproject.toml", "tests/test_a.py"}, bagimlilik={"ruff"}, diller={"python"}, kaynak_sayisi=3)
BOS = Profil()


class Test(unittest.TestCase):
    def test_gereklilik_sinyalden(self) -> None:
        ruff = Kalem("kanca", "ruff_kanca.py", "proje", K, "PostToolUse: uvx ruff check --fix")
        self.assertTrue(ak.gerekli(ruff, PY))
        self.assertFalse(ak.gerekli(ruff, BOS))
        self.assertTrue(ak.gerekli(Kalem("eklenti", "pyright-lsp@claude-plugins-official", "proje", K), PY))
        self.assertFalse(ak.gerekli(Kalem("mcp", "playwright", "proje", K), PY))
        self.assertIsNone(ak.gerekli(Kalem("skill", "ozel-is", "proje", K), PY))
        # komutta kelime parçası eşleşmez
        self.assertIsNone(ak.gerekli(Kalem("kanca", "x", "proje", K, "Stop: myruffy.sh"), PY))

    def test_kural_tablosu(self) -> None:
        k = Kalem("mcp", "playwright", "proje", K)
        durumlar = [
            (True, 0, ak.KORU),
            (True, None, ak.KORU),
            (True, 5, ak.KORU),
            (None, 0, ak.KORU),
            (None, None, ak.KORU),
            (False, None, ak.KORU),
            (False, 3, ak.KORU),
            (False, 0, ak.KAPAT),
        ]
        for gerek, n, beklenen in durumlar:
            with self.subTest(gerek=gerek, n=n):
                self.assertEqual(ak.karar_ver(k, gerek, n).karar, beklenen)

    def test_gerekli_kullanilmasa_da_kalir(self) -> None:
        k = ak.karar_ver(Kalem("mcp", "github", "proje", K), True, 0)
        self.assertIn("kullanılmasa da", k.neden)
        self.assertIsNone(k.aday)
        self.assertEqual(k.oneri, "")

    def test_liste_ve_aday(self) -> None:
        sayim = [
            (Kalem("mcp", "playwright", "proje", K), 0),  # gereksiz + kullanılmıyor: kapat
            (Kalem("mcp", "postgres", "kullanici", K), 0),  # kullanıcı düzeyi: aday salt okunur kapsamla
            (Kalem("ajan", "kod-inceleyici", "proje", K), 0),  # kapat ama ajan yazılamaz: aday yok
            (Kalem("kanca", "r", "proje", K, "PostToolUse: ruff format"), 0),  # gerekli: koru
            (Kalem("skill", "ozel-is", "proje", K), 0),  # tanınmıyor: koru
        ]
        kararlar = ak.karar_listesi(sayim, PY)
        self.assertEqual([k.karar for k in kararlar], [ak.KAPAT, ak.KAPAT, ak.KAPAT, ak.KORU, ak.KORU])
        adaylar = ak.kapat_adaylari(kararlar)
        self.assertEqual([(a.ad, a.kapsam) for a in adaylar], [("playwright", "proje"), ("postgres", "kullanici")])
        self.assertIn("yh yazmaz", kararlar[1].oneri)
        self.assertIn("onayınla", kararlar[0].oneri)


if __name__ == "__main__":
    unittest.main()
