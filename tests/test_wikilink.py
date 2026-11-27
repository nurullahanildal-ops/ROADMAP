from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import yeniden
from yolharitasi.ayar import yukle
from yolharitasi.bicim import bag_kimligi
from yolharitasi.harita import Harita


class WikilinkTesti(KasaTesti):
    def _alan_notu(self) -> str:
        return (self.kok / "yol-haritasi" / "alanlar" / "UI-UX" / "Ajanlar ekranı.md").read_text(encoding="utf-8")

    def test_bag_kimligi_iki_bicim(self) -> None:
        self.assertEqual(bag_kimligi("sorun", "S-0003"), "S-0003")
        self.assertEqual(bag_kimligi("sorun", "[[S-0003 başlık uzun]]"), "S-0003")
        self.assertEqual(bag_kimligi("karar", "[[K-0016 Ponytail eklentisi]]"), "K-0016")
        self.assertEqual(bag_kimligi("bulundu", "[[Not#^mot-ag-1b|MOT-AG-1b]]"), "MOT-AG-1b")
        self.assertEqual(bag_kimligi("bulundu", "[[Not#^mot-ag-1b]]"), "mot-ag-1b")
        self.assertEqual(bag_kimligi("kaynak", "[[F-0010 x]]"), "[[F-0010 x]]")

    def test_ayristirici_wikilink_okur(self) -> None:
        yol = next(self.kok.rglob("Ajanlar ekranı.md"))
        s = yol.read_text(encoding="utf-8").replace(
            "    - boyut:: M\n", "    - boyut:: M\n    - bulundu:: [[Ses yolu#^be-ses-1|BE-SES-1]]\n", 1
        )
        yol.write_text(s, encoding="utf-8")
        m = Harita.yukle(yukle(self.kok)).madde("ui-ajn-1b")
        self.assertEqual(m.deger("bulundu"), "BE-SES-1")

    def test_yeniden_bagla_cevirir_ve_tekrarlanir(self) -> None:
        ayar = yukle(self.kok)
        yol = next(self.kok.rglob("Ajanlar ekranı.md"))
        yol.write_text(
            yol.read_text(encoding="utf-8").replace(
                "    - boyut:: M\n", "    - boyut:: M\n    - bulundu:: be-ses-1\n    - sorun:: S-9999\n", 1
            ),
            encoding="utf-8",
        )
        r = yeniden.yeniden_bagla(ayar)
        self.assertEqual((r["cevrildi"], r["cozulmedi"]), (1, 1))
        metin = yol.read_text(encoding="utf-8")
        self.assertIn("- bulundu:: [[Ses yolu#^be-ses-1|BE-SES-1]]", metin)
        self.assertIn("- sorun:: S-9999", metin)
        m = Harita.yukle(ayar).madde("ui-ajn-1b")
        self.assertEqual(m.deger("bulundu"), "BE-SES-1")
        r2 = yeniden.yeniden_bagla(ayar)
        self.assertEqual((r2["cevrildi"], r2["zaten"]), (0, 1))

    def test_sorun_notu_dosya_adina_baglanir(self) -> None:
        ayar = yukle(self.kok)
        sd = self.kok / "yol-haritasi" / "sorunlar"
        sd.mkdir(parents=True, exist_ok=True)
        (sd / "S-0007 deneme sorunu.md").write_text("# s\n", encoding="utf-8")
        yol = next(self.kok.rglob("Ajanlar ekranı.md"))
        eski = "    - boyut:: M\n"
        yol.write_text(yol.read_text(encoding="utf-8").replace(eski, eski + "    - sorun:: S-0007\n", 1), encoding="utf-8")
        yeniden.yeniden_bagla(ayar)
        self.assertIn("- sorun:: [[S-0007 deneme sorunu]]", yol.read_text(encoding="utf-8"))
        self.assertEqual(Harita.yukle(ayar).madde("ui-ajn-1b").deger("sorun"), "S-0007")


if __name__ == "__main__":
    unittest.main()
