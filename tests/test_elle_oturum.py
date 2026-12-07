"""S-0032: "bekle" / "ret" onayı kapıyı açmaz; "ayrı oturumda açık izinle" maddesini gözetimsiz sürücü almaz."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay, suzgec
from yolharitasi.sira import elle_oturum_mu, kapi, onay_cevabi_mi, sirala

NOT = "alanlar/Backend-Çekirdek/Ses yolu.md"


class ElleOturumTesti(KasaTesti):
    def onay_yaz(self, satir: str) -> None:
        metin = self.not_metni(NOT).replace("  - dosyalar:: çekirdek/ses.py", f"  - dosyalar:: çekirdek/ses.py\n{satir}")
        self.not_yaz(NOT, metin)

    def kimlikler(self, otomatik: bool) -> list[str]:
        return [m.id for m in sirala(self.harita(), otomatik)]

    def test_bekle_cevabi_kapiyi_acmaz(self) -> None:
        self.onay_yaz("  - onay:: kişi 2026-11-28: bekle: repo açılınca (K-0094)")
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=False))
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=True))

    def test_ret_cevabi_kapiyi_acmaz(self) -> None:
        self.onay_yaz("  - onay:: kişi 2026-11-28: Hayır, iptal (K-0001)")
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=True))

    def test_onay_cevabi_kapiyi_acar(self) -> None:
        ilk = self.not_metni(NOT)
        for v in (
            "kişi 2026-11-28: Şimdi yap (panelden, 2026-11-28) (K-0119)",
            "kişi 2026-11-28 panelden: onay",
            "kişi 2026-11-27: onay: ayrı repo (K-0045)",
            "kişi 2026-11-26",
        ):
            with self.subTest(v=v):
                self.not_yaz(NOT, ilk)
                self.onay_yaz(f"  - onay:: {v}")
                self.assertIn("be-ses-3", self.kimlikler(otomatik=True))

    def test_ayri_oturum_cevabi_sohbette_acilir_kosta_kapali(self) -> None:
        self.onay_yaz("  - onay:: kişi 2026-11-28: Ayrı oturumda yap — açık izinle, gece yapılmaz (K-0111)")
        self.assertIn("be-ses-3", self.kimlikler(otomatik=False))
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=True))
        h = self.harita()
        self.assertEqual(kapi(h, h.madde("be-ses-3"), otomatik=True), "kapı: kişi (elle oturum)")

    def test_oturum_elle_onayli_olsa_da_kosta_kapali(self) -> None:
        self.onay_yaz("  - onay:: kişi 2026-11-28 panelden: onay\n  - oturum:: elle")
        self.assertIn("be-ses-3", self.kimlikler(otomatik=False))
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=True))

    def test_yuruyen_elle_madde_kosuyu_durdurmaz(self) -> None:
        # 2026-12-07: `[/]` kalmış elle oturumlu madde (EKO-GIT-10) gece koşusunu "DUR kapı: kişi (elle oturum)" ile bitirdi
        # cevaplı (karar::) madde askıya alınmaz: bırakılınca `[ ]` kalır, elle oturum alır
        self.onay_yaz("  - onay:: kişi 2026-11-28 panelden: onay\n  - oturum:: elle\n  - karar:: K-0001")
        islem.basla(self.ayar, "be-ses-3")
        p = kos.sonraki(self.ayar)
        self.assertNotIn("elle oturum", p)
        self.assertEqual(self.harita().madde("be-ses-3").kutu, " ")
        birakilan = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_geri_birakildi"]
        self.assertEqual([o["id"] for o in birakilan], ["be-ses-3"])
        self.assertNotIn("be-ses-3", self.kimlikler(otomatik=True))  # koşu yeniden almaz; elle oturum alır
        self.assertIn("be-ses-3", self.kimlikler(otomatik=False))

    def test_siniflayici(self) -> None:
        self.assertFalse(onay_cevabi_mi("Bekle, sonra sor"))
        self.assertFalse(onay_cevabi_mi("iptal"))
        self.assertTrue(onay_cevabi_mi("Şimdi yap"))
        self.assertTrue(elle_oturum_mu("Ayrı oturumda yap"))
        self.assertFalse(elle_oturum_mu("Şimdi yap"))
        self.assertFalse(suzgec._onay_mi("şimdilik değil"))


if __name__ == "__main__":
    unittest.main()
