"""MOT-SRG-15a: /yh-soru komut dosyası akışı ve komut listesi girişi."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "motor"))

from yolharitasi import komutlar  # noqa: E402

DOSYA = KOK / "commands" / "yh-soru.md"


class YhSoruKomutTest(unittest.TestCase):
    def test_komut_listesinde_aciklama_ve_zamanla(self) -> None:
        kayit = {k["ad"]: k for k in komutlar.komut_listesi()}["/yh-soru"]
        self.assertTrue(kayit["ne"].startswith("soru:"))
        self.assertTrue(kayit["arguman"])
        self.assertTrue(kayit["zaman"])
        self.assertIn("yh-soru", komutlar.KISA)

    def test_akis_adimlari_sirayla(self) -> None:
        metin = DOSYA.read_text(encoding="utf-8")
        adimlar = ["EnterPlanMode", "yh teshis", '"mercek": "teshis"', "yh sor --kisiye", "Planı `ExitPlanMode`",
                   "yh sorgula bulgu --dosya", "=fikir", "/yh-fikir F-NNNN", "yh devir"]
        yer = [metin.index(a) for a in adimlar]
        self.assertEqual(yer, sorted(yer))

    def test_bulgu_ornegi_suzgecin_istedigi_alani_yazar(self) -> None:
        metin = DOSYA.read_text(encoding="utf-8")
        ornek = next(s for s in metin.splitlines() if '"mercek": "teshis"' in s)
        alanlar = json.loads(ornek.strip().strip("`."))
        self.assertTrue({"mercek", "onem", "ozet", "kanit", "oneri"} <= set(alanlar), alanlar)

    def test_lf_satir_sonu(self) -> None:
        self.assertNotIn(b"\r\n", DOSYA.read_bytes())


if __name__ == "__main__":
    unittest.main()
