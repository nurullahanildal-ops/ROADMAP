from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi.sira import bekleme_nedeni, elle_oturum_mu, imlec, onay_cevabi_mi, sirala


class OnayPanelSorunTesti(unittest.TestCase):
    """MOT-KOS-125: Sorun bildiren panel cevabı onay sayılmasın."""

    def test_takildi_onay_degil(self) -> None:
        self.assertFalse(onay_cevabi_mi("Takıldı, geçemiyor"))
        self.assertFalse(onay_cevabi_mi("kişi 2026-12-07: takıldım"))
        self.assertFalse(onay_cevabi_mi("panel takıldı kaldı"))

    def test_hata_verdi_onay_degil(self) -> None:
        self.assertFalse(onay_cevabi_mi("Hata verdi, açılmıyor"))
        self.assertFalse(onay_cevabi_mi("kişi 2026-12-07: hata aldı"))
        self.assertFalse(onay_cevabi_mi("çöktü"))

    def test_olumlu_onek_hata_ile_onay_sayilir(self) -> None:
        # "Evet, hata verdi ama düzelttim" → olumlu önek → onay
        self.assertTrue(onay_cevabi_mi("Evet, hata verdi ama düzelttim"))
        self.assertTrue(onay_cevabi_mi("Tamam, takıldığı yeri atlayalım"))


class ElleOturumKalibiTesti(unittest.TestCase):
    def test_araya_kelime_giren_ayri_oturum(self) -> None:
        # K-0346 cevabı: araya "bir Claude" girince madde gece koşusuna düşmüştü
        k0346 = "Yönetici PowerShell'de ayrı bir Claude oturumu açarım, kurulumu birlikte yaparız (panelden, 2026-12-07)"
        self.assertTrue(elle_oturum_mu(k0346))
        self.assertTrue(elle_oturum_mu("kişi 2026-12-07: " + k0346))
        self.assertTrue(elle_oturum_mu("Ayrı oturumda yap"))
        self.assertFalse(elle_oturum_mu("Bunu ayrıca bu oturumda yap"))
        self.assertFalse(elle_oturum_mu("Ayrı dosya olsun, oturum açınca bakarım"))
        self.assertFalse(elle_oturum_mu("Ayrı bir dal aç ve işi bu gece aynı oturumda bitir"))


    def test_kosu_disinda_acik_oturumda(self) -> None:
        # MOT-KOS-130, K-0449 cevabı: madde ağı yasak gece işçisine yeniden verilmişti
        k0449 = "Koşu dışında, açık oturumda Claude indirsin (ağ izni yalnız bu iş) (panelden, 2026-12-07)"
        self.assertTrue(elle_oturum_mu(k0449))
        self.assertTrue(elle_oturum_mu("kişi 2026-12-07: " + k0449))
        self.assertTrue(elle_oturum_mu("Bunu koşunun dışında yapalım"))
        self.assertTrue(elle_oturum_mu("Açık bir oturumda indir"))
        self.assertFalse(elle_oturum_mu("Koşu dışındaki dosyalara dokunma"))
        self.assertFalse(elle_oturum_mu("Açık kalan oturum kapansın"))

    def test_elle_oturuma_izin(self) -> None:
        # S-0195, K-0811 cevabı: madde ağsız alt ajana gidip her seferinde kapanmıyordu
        k0811 = "Elle oturuma izin veriyorum: masaüstünden dizüstüne bağlanıp kaydetsin (panelden, 2026-12-10)"
        self.assertTrue(elle_oturum_mu(k0811))
        self.assertTrue(elle_oturum_mu("kişi 2026-12-10: " + k0811))
        self.assertTrue(elle_oturum_mu("Bunu elle oturumda yapalım"))
        self.assertFalse(elle_oturum_mu("Elle oturuma izin vermiyorum, gece yap"))
        self.assertFalse(elle_oturum_mu("Elle oturuma gerek yok"))


class SiraTesti(KasaTesti):
    def kimlikler(self, otomatik: bool = False) -> list[str]:
        return [m.id for m in sirala(self.harita(), otomatik)]

    def test_kurallar(self) -> None:
        h = self.harita()
        s = self.kimlikler()
        self.assertNotIn("ui-ajn-1", s, "üst madde sıraya girmez")
        self.assertNotIn("ui-ajn-1b", s, "bağımlılığı bitmemiş")
        self.assertNotIn("ui-ajn-2a", s, "[?]")
        self.assertNotIn("ui-ajn-2a-1", s, "üstü kişi kararı bekliyor")
        self.assertNotIn("be-ses-4", s, "havuz")
        self.assertNotIn("be-ses-5", s, "kisi:: el")
        self.assertNotIn("be-ses-3", s, "korunan yol")
        self.assertIn("be-ses-2", s)
        self.assertIn("ui-ajn-2b", s)
        self.assertEqual(bekleme_nedeni(h, h.madde("ui-ajn-1b")), "bekliyor: BE-SES-2")
        self.assertEqual(bekleme_nedeni(h, h.madde("ui-ajn-2a-1")), "üstü [?] UI-AJN-2a")
        self.assertTrue((bekleme_nedeni(h, h.madde("be-ses-3")) or "").startswith("kapı: korunan yol"))

    def test_kritik_yol_one_cikar(self) -> None:
        # be-ses-2 ui-ajn-1b'nin önünü açıyor; numara sırasında daha geride olsa da önce gelir
        s = self.kimlikler()
        self.assertEqual(s[0], "be-ses-2")

    def test_cevaplanan_madde_one_girer(self) -> None:
        """MOT-KOS-35d: soruda atlanan madde cevaplanınca sıranın başına geçer; ön cevap öne çekmez."""
        from yolharitasi import suzgec

        self.assertEqual(self.kimlikler()[0], "be-ses-2")
        suzgec.suz(self.ayar, "Liste kaç gün tutulsun?", "ui-ajn-2b", ["7 gün", "30 gün"], "7 gün")
        self.assertNotIn("ui-ajn-2b", self.kimlikler(), "soruda bekler")
        suzgec.cevap(self.ayar, "ui-ajn-2b", "7 gün")
        self.assertEqual(self.kimlikler()[0], "ui-ajn-2b")
        from yolharitasi.sira import tam_sira

        self.assertEqual(tam_sira(self.harita())["ui-ajn-2b"], 1)
        self.assertEqual(self.kimlikler()[1], "be-ses-2")

    def test_onden_cevap_one_cekmez(self) -> None:
        from yolharitasi import suzgec

        suzgec.onden_yaz(self.ayar, "ui-ajn-2b", "onay")
        self.assertEqual(self.kimlikler()[0], "be-ses-2")

    def test_oncelik(self) -> None:
        metin = self.not_metni("alanlar/UI-UX/Ajanlar ekranı.md").replace(
            "- [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b",
            "- [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b\n    - oncelik:: P0",
        )
        self.not_yaz("alanlar/UI-UX/Ajanlar ekranı.md", metin)
        self.assertEqual(self.kimlikler()[0], "ui-ajn-2b")

    def test_elle_oncelik_ve_numara_sirasi(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Liste.md",
            '---\ntur: alan\nkod: UI-LST\nkategori: "[[UI-UX]]"\n---\n# Liste\n\n'
            "- [ ] **1** bir [id:: ui-lst-1] ^ui-lst-1\n"
            "  - oncelik:: P3\n"
            "- [ ] **2** iki [id:: ui-lst-2] ^ui-lst-2\n"
            "- [ ] **3** üç [id:: ui-lst-3] ^ui-lst-3\n"
            "  - oncelik:: P2\n",
        )
        s = [x for x in self.kimlikler() if x.startswith("ui-lst")]
        self.assertEqual(s, ["ui-lst-3", "ui-lst-2", "ui-lst-1"])

    def test_evre_sirasi(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Evre.md",
            '---\ntur: alan\nkod: UI-EVR\nkategori: "[[UI-UX]]"\n---\n# Evre\n\n'
            "- [ ] **1** yüzey [id:: ui-evr-1] ^ui-evr-1\n"
            "  - evre:: yuzey\n"
            "- [ ] **2** evresiz [id:: ui-evr-2] ^ui-evr-2\n"
            "- [ ] **3** temel [id:: ui-evr-3] ^ui-evr-3\n"
            "  - evre:: temel\n"
            "- [ ] **4** önemli yüzey [id:: ui-evr-4] ^ui-evr-4\n"
            "  - evre:: yuzey\n"
            "  - oncelik:: P0\n",
        )
        s = [x for x in self.kimlikler() if x.startswith("ui-evr")]
        self.assertEqual(s, ["ui-evr-4", "ui-evr-3", "ui-evr-2", "ui-evr-1"])

    def test_kisi_kategorisi_otomatikte_secilmez(self) -> None:
        self.assertIn("guv-ony-1", self.kimlikler(otomatik=False))
        self.assertNotIn("guv-ony-1", self.kimlikler(otomatik=True))

    def test_kos_kapsami_yalniz_o_kategori(self) -> None:
        h = self.harita()
        h.ayar.ham["kos"] = {"yalniz": ["ui"]}  # kişi isteği 2026-12-05: koşu yalnız bir kategoriyi sürer
        oto = [m.id for m in sirala(h, otomatik=True)]
        self.assertTrue(oto)
        self.assertTrue(all(i.startswith("ui-") for i in oto), oto)
        dis = h.maddeler["be-ses-3"]
        self.assertIn("kapsam dışı", bekleme_nedeni(h, dis, otomatik=True) or "")
        self.assertNotIn("kapsam", bekleme_nedeni(h, dis, otomatik=False) or "")  # elle seçim kapsamdan etkilenmez
        self.assertTrue(any(not i.startswith("ui-") for i in [m.id for m in sirala(h)]))

    def test_onay_kapiyi_acar(self) -> None:
        metin = self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md").replace(
            "  - dosyalar:: çekirdek/ses.py", "  - dosyalar:: çekirdek/ses.py\n  - onay:: kişi 2026-11-26"
        )
        self.not_yaz("alanlar/Backend-Çekirdek/Ses yolu.md", metin)
        self.assertIn("be-ses-3", self.kimlikler())

    def test_tek_yapilan_imlec(self) -> None:
        metin = self.not_metni("alanlar/UI-UX/Ajanlar ekranı.md").replace("- [ ] **2b**", "- [/] **2b**")
        self.not_yaz("alanlar/UI-UX/Ajanlar ekranı.md", metin)
        m = imlec(self.harita())
        assert m is not None
        self.assertEqual(m.id, "ui-ajn-2b")

    def test_dongu_siraya_girmez(self) -> None:
        self.not_yaz(
            "alanlar/UI-UX/Döngü.md",
            '---\ntur: alan\nkod: UI-DNG\nkategori: "[[UI-UX]]"\n---\n# Döngü\n\n'
            "- [ ] **1** a [id:: ui-dng-1] [dependsOn:: ui-dng-2] ^ui-dng-1\n"
            "- [ ] **2** b [id:: ui-dng-2] [dependsOn:: ui-dng-1] ^ui-dng-2\n"
            "- [ ] **3** üst [id:: ui-dng-3] ^ui-dng-3\n"
            "  - [ ] **3a** üstünü bekleyen çocuk [id:: ui-dng-3a] [dependsOn:: ui-dng-3] ^ui-dng-3a\n",
        )
        h = self.harita()
        gruplar = h.dongu_listesi()
        self.assertIn(["ui-dng-1", "ui-dng-2"], gruplar)
        self.assertIn(["ui-dng-3", "ui-dng-3a"], gruplar)
        s = self.kimlikler()
        for k in ("ui-dng-1", "ui-dng-2", "ui-dng-3a"):
            self.assertNotIn(k, s)


if __name__ == "__main__":
    unittest.main()
