"""EKO-KSF-52 (ders: koşu hazır iş varken boşta): eşitleme korumaları sessiz dönmez, sebep kayda ve `kos durum`'a düşer."""

from __future__ import annotations

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import ekip_esit, ekip_kos, engel_iz, kos


class KorumaSebebiTesti(EkipKurulum):
    def kirlet(self) -> None:
        (self.kok / "yarim.txt").write_text("x\n", encoding="utf-8")

    def neden(self, ad: str) -> str:
        return str(engel_iz.oku(self.ayar).get(ad, {}).get("neden", ""))

    def test_bosta_esitle_kirli_agac_sebep_yazar_ve_kalkinca_siler(self) -> None:
        self.kirlet()
        self.assertFalse(ekip_kos.bosta_esitle(self.ayar))
        self.assertIn("yarim.txt", self.neden("bosta_esitle"))
        self.assertIn("koruma boşta eşitleme yapılmıyor", kos.durum_metni(self.ayar))
        (self.kok / "yarim.txt").unlink()
        ekip_kos.bosta_esitle(self.ayar)
        self.assertEqual(self.neden("bosta_esitle"), "")

    def test_bosta_ana_baska_dalda_sebep_yazar(self) -> None:
        git(self.kok, "checkout", "--quiet", "-b", "yan")
        self.assertFalse(ekip_kos.bosta_esitle(self.ayar))
        self.assertIn("yan dalında", self.neden("ana_it"))
        git(self.kok, "checkout", "--quiet", "main")
        ekip_kos.bosta_esitle(self.ayar)
        self.assertEqual(self.neden("ana_it"), "")

    def test_oto_esitle_kirli_agac_sebep_yazar(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[ekip]\noto_esitle = true\n", encoding="utf-8")
        git(self.kok, "commit", "--quiet", "-am", "oto esitle")
        self.kirlet()
        self.assertEqual(ekip_esit.tur(self.ayar, kosu=False), [])
        self.assertIn("yarim.txt", self.neden("esitle"))
        (self.kok / "yarim.txt").unlink()
        ekip_esit.tur(self.ayar, kosu=False)
        self.assertEqual(self.neden("esitle"), "")
