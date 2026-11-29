"""MOT-BAS-37b: `yh guvenlik liste`: kayıtlı açıklar durumlarıyla (açık, düzeldi, doğrulandı) tek listede."""

from __future__ import annotations

import contextlib
import io
import unittest

from tests.ornek import KasaTesti
from yolharitasi import cli, guvenlik, islem
from yolharitasi.hata import YhHata


class GuvenlikListeTesti(KasaTesti):
    def _kur(self) -> None:
        islem.sorun(self.ayar, "be-ses-3", "log'da parola", "guvenlik", ciddiyet="dusuk")  # S-0001 açık
        islem.sorun(self.ayar, "be-ses-2", "API anahtarı depoda", "guvenlik", ciddiyet="kritik")  # S-0002 açık
        islem.sorun(self.ayar, "be-ses-4", "SQL birleştirme", "guvenlik", ciddiyet="yuksek")  # S-0003 düzeldi
        islem.kapat(self.ayar, "S-0003", "düzeldi")
        islem.sorun(self.ayar, "be-ses-5", "CORS her yere açık", "guvenlik", ciddiyet="orta")  # S-0004 doğrulandı
        islem.kapat(self.ayar, "S-0004", "düzeldi")
        islem._on_ayarla(self.harita().sorunlar["S-0004"].yol, "dogrulama", "dogrulandi")
        islem.sorun(self.ayar, "be-ses-5", "Node yolunda takılma", "engel")  # güvenlik değil: listede yok

    def test_durumlar_ve_sira(self) -> None:
        self._kur()
        h = self.harita()
        g = guvenlik.acikler(h)
        self.assertEqual([s.id for s in g["acik"]], ["S-0002", "S-0001"], "kritik önce")
        self.assertEqual([s.id for s in g["duzeldi"]], ["S-0003"])
        self.assertEqual([s.id for s in g["dogrulandi"]], ["S-0004"])
        self.assertEqual(g["curutuldu"], [])
        m = guvenlik.liste(h)
        self.assertTrue(m.startswith("Güvenlik açıkları: 4 (açık 2 · düzeldi 1 · doğrulandı 1)"), m)
        self.assertNotIn("Node yolunda", m, "yalnız güvenlik türü")
        self.assertNotIn("Çürütüldü", m, "boş grup yazılmaz")
        satirlar = m.splitlines()
        self.assertLess(satirlar.index("## Açık (2)"), satirlar.index("## Düzeldi (1)"))
        self.assertLess(satirlar.index("## Düzeldi (1)"), satirlar.index("## Doğrulandı (1)"))
        kritik = next(x for x in satirlar if x.startswith("- S-0002"))
        self.assertIn("[kritik] API anahtarı depoda · madde BE-SES-2 · çözüm BE-SES-6", kritik)

    def test_durum_suzgeci_ve_denetim_notu(self) -> None:
        self._kur()
        islem._on_ayarla(self.harita().sorunlar["S-0001"].yol, "dogrulama", "dogrulandi")
        islem._on_ayarla(self.harita().sorunlar["S-0003"].yol, "dogrulama", "curutuldu")
        h = self.harita()
        m = guvenlik.liste(h, "acik")
        self.assertIn("S-0001 [dusuk] log'da parola · madde BE-SES-3 · denetim: dogrulandi", m, "açık kayıt açık kalır")
        self.assertNotIn("## Düzeldi", m)
        self.assertIn("## Çürütüldü (1)", guvenlik.liste(h, "curutuldu"))
        self.assertIn("Düzeldi durumunda açık yok.", guvenlik.liste(h, "duzeldi"))
        with self.assertRaises(YhHata):
            guvenlik.liste(h, "kapali")

    def test_bos(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "Node yolunda takılma", "engel")
        self.assertEqual(guvenlik.liste(self.harita()), "Kayıtlı güvenlik açığı yok.")

    def test_cli(self) -> None:
        self._kur()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "guvenlik", "liste", "--durum", "dogrulandi"])
        self.assertIn(kod, (0, None))
        self.assertIn("## Doğrulandı (1)", cikti.getvalue())
        self.assertIn("S-0004 [orta] CORS her yere açık", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
