"""Madde / dal taşıma: yeni kimlik, kaynakta yönlendirme satırı, bağ yeniden yazımı (MOT-DZN-1a, 1b)."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from yolharitasi import cli, olay, tasi
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

from .ornek import KasaTesti

KAYNAK = "alanlar/UI-UX/Ajanlar ekranı.md"
HEDEF = "alanlar/Backend-Çekirdek/Ses yolu.md"


class TasimaTesti(KasaTesti):
    def _hatalar(self) -> set[str]:
        return {str(b) for b in dogrula(self.ayar) if b.seviye == "hata"}

    def _metinler(self) -> tuple[str, str]:
        return self.not_metni(KAYNAK), self.not_metni(HEDEF)

    def test_dal_yeni_kimlikle_yazilir(self) -> None:
        once = self._hatalar()
        r = tasi.tasi(self.ayar, "UI-AJN-1", "BE-SES")
        self.assertEqual(r.eslesme, {"ui-ajn-1": "be-ses-6", "ui-ajn-1a": "be-ses-6a", "ui-ajn-1b": "be-ses-6b"})
        h = self.harita()
        kok = h.madde("be-ses-6")
        self.assertEqual([c.id for c in kok.cocuklar], ["be-ses-6a", "be-ses-6b"])
        self.assertEqual(kok.baslik, "Tüm ajanlar kart olarak sıralanır")
        self.assertEqual(kok.blok, "be-ses-6")
        self.assertEqual(h.madde("be-ses-6a").kutu, "x")
        self.assertEqual(h.madde("be-ses-6a").deger("kanit"), "test 4/4")
        b = h.madde("be-ses-6b")
        self.assertEqual(b.bagimli, ["be-ses-2"])
        self.assertEqual(b.deger("boyut"), "M")
        self.assertEqual(self._hatalar(), once)

    def test_kaynakta_yonlendirme_kalir(self) -> None:
        tasi.tasi(self.ayar, "UI-AJN-1", "BE-SES")
        h = self.harita()
        for eski, yeni in (("ui-ajn-1", "BE-SES-6"), ("ui-ajn-1a", "BE-SES-6a"), ("ui-ajn-1b", "BE-SES-6b")):
            m = h.madde(eski)
            self.assertEqual(m.kutu, "-")
            self.assertEqual(m.deger("tasindi"), f"Örnek:{yeni}")
            self.assertEqual(m.bagimli, [])
            self.assertEqual(list(m.alanlar), ["tasindi"])
        self.assertEqual(h.madde("ui-ajn-1b").ust, h.madde("ui-ajn-1"))
        self.assertIn("Kişinin serbest notu", self.not_metni(KAYNAK))

    def test_dal_ici_bag_yeni_kimlige_yazilir(self) -> None:
        metin = self.not_metni(KAYNAK).replace("[dependsOn:: be-ses-2]", "[dependsOn:: ui-ajn-1a, be-ses-2]")
        self.not_yaz(KAYNAK, metin)
        tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        self.assertEqual(self.harita().madde("be-ses-6b").bagimli, ["be-ses-6a", "be-ses-2"])

    def test_alt_madde_hedefte_kok_olur_ve_numara_geri_donmez(self) -> None:
        r = tasi.tasi(self.ayar, "ui-ajn-2b", "BE-SES")
        self.assertEqual(r.eslesme, {"ui-ajn-2b": "be-ses-6"})
        self.assertIsNone(self.harita().madde("be-ses-6").ust)
        r = tasi.tasi(self.ayar, "be-ses-6", "GUV-ONY")
        self.assertEqual(r.eslesme, {"be-ses-6": "guv-ony-2"})
        r = tasi.tasi(self.ayar, "ui-ajn-1a", "BE-SES")
        self.assertEqual(r.eslesme, {"ui-ajn-1a": "be-ses-7"})

    def test_devam_notundaki_alt_madde_de_gider(self) -> None:
        devam = "alanlar/UI-UX/Ajanlar ekranı 2.md"
        self.not_yaz(
            devam,
            '---\ntur: alan\nkategori: "[[UI-UX]]"\nkod: UI-AJN\n---\n# Ajanlar ekranı (2. parça)\n\n'
            "- [ ] **1c** Devamdaki iş [id:: ui-ajn-1c] ^ui-ajn-1c\n  - ust:: ui-ajn-1\n",
        )
        r = tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        self.assertEqual(r.eslesme["ui-ajn-1c"], "be-ses-6c")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-6c").ust, h.madde("be-ses-6"))
        self.assertIsNone(h.madde("be-ses-6c").deger("ust"))
        self.assertEqual(h.madde("ui-ajn-1c").kutu, "-")
        self.assertEqual(h.madde("ui-ajn-1c").ust, h.madde("ui-ajn-1"))

    def test_dolu_hedefte_devam_notu(self) -> None:
        self.not_yaz(HEDEF, self.not_metni(HEDEF) + "\n" + "dolgu satırı\n" * 600)
        r = tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        self.assertNotEqual(r.hedef.yol.name, "Ses yolu.md")
        self.assertEqual(self.harita().madde("be-ses-6").alan.yol, r.hedef.yol)

    def test_sim_yazmaz(self) -> None:
        once = self._metinler()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "tasi", "UI-AJN-1", "--hedef", "BE-SES", "--sim"])
        self.assertEqual(kod, 0)
        self.assertIn("UI-AJN-1b -> BE-SES-6b", cikti.getvalue())
        self.assertEqual(self._metinler(), once)

    def test_komut_tasir(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--kok", str(self.kok), "tasi", "ui-ajn-2b", "--hedef", "Örnek:BE-SES"]), 0)
        self.assertEqual(self.harita().madde("ui-ajn-2b").deger("tasindi"), "Örnek:BE-SES-6")

    def test_retler_hicbir_sey_yazmaz(self) -> None:
        once = self._metinler()
        for kimlik, hedef, neden in (
            ("ui-ajn-1", "UI-AJN", "zaten"),
            ("ui-ajn-1", "YOK-ALN", "alan yok"),
            ("ui-ajn-1", "baska:BE-SES", "MOT-DZN-2"),
        ):
            with self.subTest(neden=neden), self.assertRaisesRegex(YhHata, neden):
                tasi.tasi(self.ayar, kimlik, hedef)
        self.assertEqual(self._metinler(), once)

    def test_dis_bag_yeni_kimlige_yazilir(self) -> None:
        once = self._hatalar()
        self.not_yaz(
            KAYNAK,
            self.not_metni(KAYNAK)
            + "\n- [ ] **9** Bağlı iş [id:: ui-ajn-9] [dependsOn:: ui-ajn-1a, be-ses-2] ^ui-ajn-9\n"
            "  - bulundu:: UI-AJN-1a\n  - kaynak:: [[Ajanlar ekranı#^ui-ajn-1|UI-AJN-1]]\n"
            "\nDüz metin: UI-AJN-1 anması kalır.\n",
        )
        sorun = "sorunlar/S-0900 deneme.md"
        self.not_yaz(
            sorun,
            "---\ntur: sorun\nid: S-0900\nmadde: ui-ajn-1a\nsorun_turu: borc\ndurum: acik\ncozum: ui-ajn-1\n---\n"
            "# S-0900 deneme\n\n- Madde: [[Ajanlar ekranı#^ui-ajn-1a|UI-AJN-1a]]\n",
        )
        r = tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        h = self.harita()
        m = h.madde("ui-ajn-9")
        self.assertEqual(m.bagimli, ["be-ses-6a", "be-ses-2"])
        self.assertEqual(m.deger("bulundu"), "BE-SES-6a")
        self.assertEqual(m.deger("kaynak"), "[[Ses yolu#^be-ses-6|BE-SES-6]]")
        self.assertEqual((h.sorunlar["S-0900"].madde, h.sorunlar["S-0900"].cozum), ("be-ses-6a", "be-ses-6"))
        self.assertIn("[[Ses yolu#^be-ses-6a|", self.not_metni(sorun))
        self.assertIn("Düz metin: UI-AJN-1 anması", self.not_metni(KAYNAK))
        self.assertTrue(any(s.startswith("bağ: sorunlar/") for s in r.satirlar))
        self.assertEqual(self._hatalar(), once)
        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "tasi"]
        self.assertEqual([(k["id"], k["yeni"]) for k in kayit], [("ui-ajn-1", "be-ses-6")])

    def test_dogrula_bozulursa_geri_alinir(self) -> None:
        self.not_yaz(HEDEF, self.not_metni(HEDEF) + "\n" + "dolgu satırı\n" * 600)  # devam notu da silinmeli
        once = {y: y.read_bytes() for y in self.kok.rglob("*.md")}
        with (
            mock.patch.object(tasi, "_hatalar", side_effect=[[], ["yeni hata"]]),
            self.assertRaisesRegex(YhHata, "geri alındı"),
        ):
            tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        self.assertEqual({y: y.read_bytes() for y in self.kok.rglob("*.md")}, once)
        self.assertFalse([k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "tasi"])

    def test_yapiliyor_ve_tasinmis_reddedilir(self) -> None:
        self.not_yaz(KAYNAK, self.not_metni(KAYNAK).replace("- [ ] **2b**", "- [/] **2b**"))
        with self.assertRaisesRegex(YhHata, "yapılıyor"):
            tasi.tasi(self.ayar, "ui-ajn-2", "BE-SES")
        tasi.tasi(self.ayar, "ui-ajn-1a", "BE-SES")
        with self.assertRaisesRegex(YhHata, "taşınmış"):
            tasi.tasi(self.ayar, "ui-ajn-1a", "GUV-ONY")

    def test_onceden_tasinan_alt_madde_yerinde_kalir(self) -> None:
        tasi.tasi(self.ayar, "ui-ajn-1a", "GUV-ONY")
        r = tasi.tasi(self.ayar, "ui-ajn-1", "BE-SES")
        self.assertEqual(sorted(r.eslesme), ["ui-ajn-1", "ui-ajn-1b"])
        self.assertEqual(self.harita().madde("ui-ajn-1a").deger("tasindi"), "Örnek:GUV-ONY-2")


if __name__ == "__main__":
    unittest.main()
