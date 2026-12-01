from __future__ import annotations

import contextlib
import io
import re
import unittest

from tests.ornek import KasaTesti
from yolharitasi.cli import main
from yolharitasi.sira import sirala

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = "- [ ] **6** Yayın hazırlığı [id:: be-ses-6] ^be-ses-6\n  - evre:: son\n"
DIGER = ("alanlar/UI-UX/Ajanlar ekranı.md", SES, "alanlar/Güvenlik ve onay/Onay akışı.md")


class SonEvreYollariTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)

    def yh(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, cikti.getvalue()

    def sirada(self) -> list[str]:
        return [m.id for m in sirala(self.harita())]

    def digerleri_kapat(self, kutu: str) -> None:
        for goreli in DIGER:
            self.not_yaz(goreli, re.sub(r"\[[ ?/!]\](?= \*\*(?!6\*\*))", kutu, self.not_metni(goreli)))

    def test_kapali_kapi_sira_listesine_sokmaz(self) -> None:
        self.assertNotIn("be-ses-6", self.sirada())

    def test_komutla_acilinca_siraya_girer_kapatinca_cikar(self) -> None:
        kod, cikti = self.yh("evre", "ac")
        self.assertEqual(kod, 0)
        self.assertIn("açıldı", cikti)
        self.assertIn("be-ses-6", self.sirada())
        kod, cikti = self.yh("evre", "kapat")
        self.assertEqual(kod, 0)
        self.assertIn("kapatıldı", cikti)
        self.assertNotIn("be-ses-6", self.sirada())

    def test_gecersiz_evre_komutu_hata_verir(self) -> None:
        kod, _ = self.yh("evre", "ac", "sonn")
        self.assertNotEqual(kod, 0)

    def test_proje_bitince_kendiliginden_siraya_girer(self) -> None:
        self.assertNotIn("be-ses-6", self.sirada())
        self.digerleri_kapat("[x]")
        self.assertIn("be-ses-6", self.sirada())

    def test_iptal_edilen_isler_kapiyi_tutmaz(self) -> None:
        self.digerleri_kapat("[-]")
        self.assertIn("be-ses-6", self.sirada())

    def test_kisi_onayi_siraya_sokmaz(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace(YAYIN, YAYIN + "  - onay:: kişi 2026-11-29\n"))
        self.assertNotIn("be-ses-6", self.sirada())


if __name__ == "__main__":
    unittest.main()
