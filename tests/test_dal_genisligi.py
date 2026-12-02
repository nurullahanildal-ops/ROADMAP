"""MOT-BAS-112a: onay sorusu ve fikir yerleştirmede dal genişliği (F-0054)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import hat, islem


class DalGenisligiTesti(KasaTesti):
    def dal_kur(self, dosya: str | None) -> str:
        ust = islem.ekle(self.ayar, "BE-SES", "Yeni dal")
        for i in range(3):
            islem.ekle(self.ayar, None, f"İş {i}", ust=ust, alanlar={"dosyalar": dosya or f"m{i}.py"})
        return ust

    def test_ayrik_dosya_uyarisiz(self) -> None:
        ust = self.dal_kur(None)
        h = self.harita()
        satir = hat.dal_genisligi(self.ayar, h, [h.madde(ust)], tavan=3)
        self.assertEqual(len(satir), 1, satir)
        self.assertIn("hızlanma 3.00×", satir[0])
        self.assertIn(f"ajan: {h.madde(ust).kod} 3", satir[0])

    def test_ortak_dosya_uyari_ve_oneri(self) -> None:
        ust = self.dal_kur("ortak.py")
        h = self.harita()
        satir = hat.dal_genisligi(self.ayar, h, [h.madde(ust)], tavan=3)
        self.assertIn(f"ajan: {h.madde(ust).kod} 1", satir[0])
        self.assertEqual(len(satir), 2, satir)
        self.assertIn("eşik 2.01× altında (ortak dosya (ortak.py", satir[1])
        self.assertIn("yeniden bölme önerisi: aynı dosyaya dokunan", satir[1])

    def test_tavan_1_uyarisiz_esik_ayari(self) -> None:
        ust = self.dal_kur("ortak.py")
        h = self.harita()
        self.assertEqual(len(hat.dal_genisligi(self.ayar, h, [h.madde(ust)], tavan=1)), 1)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[paralel]\nesik_hiz = 0.3\n", encoding="utf-8", newline="\n")
        self.assertEqual(len(hat.dal_genisligi(self.ayar, h, [h.madde(ust)], tavan=3)), 1, "eşik 0,9 altı değil")

    def test_kritik_yol_onerisi(self) -> None:
        h = self.harita()
        satir = hat.dal_genisligi(self.ayar, h, [h.madde("ui-ajn-1"), h.madde("ui-ajn-2")], tavan=3)
        self.assertIn("UI-AJN-1 1", satir[0])
        self.assertTrue(satir[-1].startswith("uyarı:"), satir)

    def test_bos(self) -> None:
        h = self.harita()
        self.assertEqual(hat.dal_genisligi(self.ayar, h, [h.madde("be-ses-1")], tavan=3), [])


if __name__ == "__main__":
    import unittest

    unittest.main()
