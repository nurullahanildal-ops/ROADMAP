from __future__ import annotations

import re
import unittest

from tests.ornek import KasaTesti
from yolharitasi import beyin, devir, evre, kos, olay
from yolharitasi.hata import YhHata
from yolharitasi.sira import bekleme_nedeni, son_evre_bekleyenler

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [ ] **6** Yayın hazırlığı [id:: be-ses-6] ^be-ses-6\n  - evre:: son\n"


class EvreAcKapatTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)

    def neden(self) -> str | None:
        h = self.harita()
        return bekleme_nedeni(h, h.madde("be-ses-6"))

    def test_ac_kapiyi_acar_kapat_geri_kapatir(self) -> None:
        self.assertIsNotNone(self.neden())
        self.assertIn("açıldı", evre.degistir(self.ayar, "ac"))
        self.assertIsNone(self.neden())
        self.assertIn("zaten açık", evre.degistir(self.ayar, "ac"))
        self.assertIn("kapatıldı", evre.degistir(self.ayar, "kapat"))
        self.assertIsNotNone(self.neden())
        self.assertIn("zaten kapalı", evre.degistir(self.ayar, "kapat"))

    def test_gecersiz_ve_ana_evre_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            evre.degistir(self.ayar, "ac", "sonn")
        with self.assertRaises(YhHata):
            evre.degistir(self.ayar, "ac", "ana")

    def test_olay_yazilir(self) -> None:
        evre.degistir(self.ayar, "ac")
        k = [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == "evre_acildi"]
        self.assertEqual(k[-1]["evre"], "son")

    def test_neden_bekliyor_turkce_anlatir(self) -> None:
        h = self.harita()
        metin = beyin.neden_bekliyor(self.ayar, h, "be-ses-6")
        self.assertIn("yh evre ac son", metin)

    def test_bekleyenler_listesi(self) -> None:
        h = self.harita()
        self.assertEqual([m.id for m in son_evre_bekleyenler(h)], ["be-ses-6"])
        evre.degistir(self.ayar, "ac")
        self.assertEqual(son_evre_bekleyenler(self.harita()), [])

    def test_devir_karti_son_evre_bekledigini_yazar(self) -> None:
        # ana işler kişi sorusunda ([?]) takılı: sırada iş yok, yalnız son evre bekliyor
        for goreli in ("alanlar/UI-UX/Ajanlar ekranı.md", SES, "alanlar/Güvenlik ve onay/Onay akışı.md"):
            self.not_yaz(goreli, re.sub(r"\[[ /!]\](?= \*\*(?!6\*\*))", "[?]", self.not_metni(goreli)))
        kart = devir.kart(self.ayar, yaz=False)
        self.assertIn("son evre bekliyor: 1 iş", kart)
        self.assertIn("yh evre ac son", kart)

    def test_yuruyen_son_evre_maddesi_kosuyu_kilitlemez(self) -> None:
        # 2026-12-09: işçi son evre maddesinde (YAY-HER-12b) yeni madde açtı, kapanış kapıya takıldı; `[/]` kalan madde
        # her seçimde dönüp iki makinenin koşusunu "son evre: proje bitmedi" diye bekletti, açılan maddeler yürümedi
        self.not_yaz(SES, self.not_metni(SES).replace("- [ ] **6** Yayın", "- [/] **6** Yayın"))
        self.assertEqual(self.harita().madde("be-ses-6").kutu, "/")
        p = kos.sonraki(self.ayar)
        self.assertNotIn("son evre", p)
        self.assertEqual(self.harita().madde("be-ses-6").kutu, " ")
        birakilan = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_geri_birakildi"]
        self.assertEqual(birakilan[-1]["id"], "be-ses-6")


if __name__ == "__main__":
    unittest.main()
