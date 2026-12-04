"""MOT-KOS-100c: dış eylem tek onayı. Soru tam metinli; evet tek eylemi açar, hayır maddeyi bekletir."""

from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kanca, kos, kutu, suzgec
from yolharitasi.sira import bekleme_nedeni, imlec, onayli

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
ICERIK = "Sürüm 2 duyurusu: " + "yeni ses yolu hazır, " * 12 + "SON-SOZ"
YAYIN = (
    "- [ ] **7** Sürümü sosyal medyada paylaş [id:: be-ses-7] ^be-ses-7\n"
    "  - tur:: dis_eylem\n"
    "  - hedef:: ornek.invalid duyuru hesabı\n"
    "  - tutar:: 25 TL\n"
    f"  - icerik:: {ICERIK}\n"
)


class TekOnayTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": ev.name, "YH_KOS_SURUCU": "1"})
        p.start()
        self.addCleanup(p.stop)
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)
        kos.askiya_al(self.ayar)
        canli = mock.patch.object(kos, "canli_oku", return_value={"madde": {"id": "be-ses-7"}})
        canli.start()
        self.addCleanup(canli.stop)

    def komut(self, metin: str) -> str | None:
        """None: komut geçti; yoksa red nedeni."""
        c = kanca.git({"cwd": str(self.kok), "tool_name": "Bash", "tool_input": {"command": metin}})
        return None if c is None else str(c["hookSpecificOutput"]["permissionDecisionReason"])

    def cevapla(self, metin: str) -> None:
        suzgec.cevap(self.ayar, "be-ses-7", metin)

    def evet(self) -> None:
        self.cevapla("Evet, yalnız bu eylemi bir kez yap")

    def test_soru_tam_metinli(self) -> None:
        soru = str(self.harita().madde("be-ses-7").deger("soru"))
        for parca in ("hedef: ornek.invalid duyuru hesabı", "tutar: 25 TL", ICERIK, "bir kez"):
            self.assertIn(parca, soru)
        k = next(k for k in kutu.bekleyenler() if k["madde"] == "BE-SES-7")
        self.assertIn(ICERIK, k["soru"])
        self.assertTrue(k["oneri"].startswith("Bekle"))

    def test_evet_tek_eylemi_acar(self) -> None:
        self.assertIsNotNone(self.komut("git push"))
        self.evet()
        self.assertTrue(onayli(self.harita().madde("be-ses-7")))
        self.assertIsNone(self.komut("git status"))  # iç komut onayı harcamaz
        self.assertIsNone(self.komut("git push"))
        self.assertIn("dış eylem", self.komut("git push") or "")

    def test_harcanan_onay_geri_gelmez_yeniden_sorulur(self) -> None:
        self.evet()
        self.assertIsNone(self.komut("git push"))
        self.assertEqual(suzgec.kapi_cevabi_uygula(self.ayar), [])
        self.assertFalse(onayli(self.harita().madde("be-ses-7")))
        self.assertIn("BE-SES-7", kos.askiya_al(self.ayar))
        self.evet()
        self.assertIsNone(self.komut("git push"))

    def test_tek_komutta_iki_eylem_red_onay_durur(self) -> None:
        self.evet()
        self.assertIn("tek onay", self.komut("git push && npm publish") or "")
        self.assertIsNone(self.komut("git push"))

    def test_icerik_degisirse_onay_gecmez(self) -> None:
        self.evet()
        self.not_yaz(SES, self.not_metni(SES).replace("tutar:: 25 TL", "tutar:: 2500 TL"))
        self.assertIsNotNone(self.komut("git push"))
        self.assertFalse(onayli(self.harita().madde("be-ses-7")))

    def test_hayir_maddeyi_bekletir(self) -> None:
        self.cevapla("Hayır: bu eylem yapılmasın")
        h = self.harita()
        self.assertFalse(onayli(h.madde("be-ses-7")))
        self.assertIsNotNone(bekleme_nedeni(h, h.madde("be-ses-7"), otomatik=True))
        m = imlec(h, otomatik=True)
        self.assertTrue(m is None or m.id != "be-ses-7")
        self.assertIsNotNone(self.komut("git push"))

    def test_on_cevap_acmaz(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).replace("[?] **7**", "[ ] **7**"))
        suzgec.onden_yaz(self.ayar, "be-ses-7", "Evet")
        self.assertEqual(suzgec.onden_uygula(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
