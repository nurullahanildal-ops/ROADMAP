from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import sorgu_paket, sorgu_tara

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YABANCI = "Ajan kartlarında ajanlar ekranı görseli tıklanabilir"


class YanlisYerTesti(KasaTesti):
    def _ekle(self, *satirlar: str) -> None:
        self.not_yaz(SES, self.not_metni(SES) + "\n".join(satirlar) + "\n")

    def _l(self) -> list[dict[str, str]]:
        return [b for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "L"]

    def _motor(self, ad: str) -> None:
        (self._gecici / ad).mkdir()
        t = self.kok / ".yolharitasi.toml"
        ek = f'\n[[motor]]\nad = "{ad}"\nkok = "../{ad}"\n'
        t.write_text(t.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")

    def test_yerli_yerinde_harita_bulgu_vermez(self) -> None:
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertNotIn("L", s["sayim"])
        self.assertEqual(self._l(), [])

    def test_baska_alanla_eslesen_madde_aday_ve_puanla_bulgu(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        bul = self._l()
        self.assertEqual(len(bul), 1, bul)
        self.assertIn("BE-SES-6", bul[0]["ozet"])
        self.assertIn("aday alan UI-AJN", bul[0]["ozet"])
        self.assertRegex(bul[0]["ozet"], r"puan \d\.\d\d, kendi \d\.\d\d")
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, bul[0]["kanit"]))
        yol, _, no = bul[0]["kanit"].rpartition(":")
        self.assertIn("be-ses-6", (self.ayar.kok / yol).read_text(encoding="utf-8").splitlines()[int(no) - 1])

    def test_sade_metni_de_okunur(self) -> None:
        self._ekle("- [ ] **6** Yeni iş [id:: be-ses-6] ^be-ses-6", f"  - sade:: {YABANCI}")
        self.assertEqual(len(self._l()), 1)

    def test_ayni_kodlu_devam_notu_ayri_alan_sayilmaz(self) -> None:
        yol = "alanlar/Backend-Çekirdek/Ses yolu 2.md"
        bas = '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-SES\n---\n'
        self.not_yaz(yol, bas + f"# {YABANCI}\n")
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self.assertEqual(self._l(), [])

    def test_bitmis_ve_kisa_madde_atlanir(self) -> None:
        self._ekle(
            f"- [x] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6",
            "- [ ] **7** Ajan kartı [id:: be-ses-7] ^be-ses-7",
        )
        self.assertEqual(self._l(), [])

    def test_baska_motor_adi_gecen_madde(self) -> None:
        self._motor("Pusula")
        self._ekle("- [ ] **6** Pusula'nın rapor çıktısı düzeltilir [id:: be-ses-6] ^be-ses-6")
        bul = self._l()
        self.assertEqual(len(bul), 1, bul)
        self.assertIn("aday motor Pusula", bul[0]["ozet"])

    def test_bozuk_motor_ayari_taramayi_durdurmaz(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[[motor]]\nad = "eksik"\n', encoding="utf-8", newline="\n")
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self.assertEqual(len(self._l()), 1)

    def test_metin_ciktisinda_L_satiri(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        _, cikti = sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("L yanlış yer: 1", cikti)


if __name__ == "__main__":
    unittest.main()
