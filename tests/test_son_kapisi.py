from __future__ import annotations

import re
import unittest

from tests.ornek import KasaTesti
from yolharitasi import olay
from yolharitasi.sira import bekleme_nedeni

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [ ] **6** Yayın hazırlığı [id:: be-ses-6] ^be-ses-6\n  - evre:: son\n"


class SonKapisiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)

    def neden(self) -> str | None:
        h = self.harita()
        return bekleme_nedeni(h, h.madde("be-ses-6"))

    def test_son_dis_acik_yaprak_varken_bekler(self) -> None:
        self.assertRegex(self.neden() or "", r"^son evre: proje bitmedi \(\d+ açık\)$")

    def test_ana_evre_maddesi_etkilenmez(self) -> None:
        h = self.harita()
        self.assertIsNone(bekleme_nedeni(h, h.madde("be-ses-2")))

    def test_kisi_onayi_kapiyi_acmaz(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace(YAYIN, YAYIN + "  - onay:: kişi 2026-11-29\n"))
        self.assertRegex(self.neden() or "", r"^son evre: proje bitmedi")

    def test_evre_acildi_olayi_gecirir(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="ana")
        self.assertIsNotNone(self.neden())
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")
        self.assertIsNone(self.neden())

    def test_son_disi_yaprak_bitince_kendiliginden_girer(self) -> None:
        for goreli in ("alanlar/UI-UX/Ajanlar ekranı.md", SES, "alanlar/Güvenlik ve onay/Onay akışı.md"):
            self.not_yaz(goreli, re.sub(r"\[[ ?/!]\](?= \*\*(?!6\*\*))", "[x]", self.not_metni(goreli)))
        self.assertIsNone(self.neden())

    def test_alan_on_bilgisindeki_evre_okunur(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace("kod: BE-SES\n", "kod: BE-SES\nevre: son\n").replace(YAYIN, ""))
        h = self.harita()
        self.assertRegex(bekleme_nedeni(h, h.madde("be-ses-2")) or "", r"bekliyor|son evre")


if __name__ == "__main__":
    unittest.main()
