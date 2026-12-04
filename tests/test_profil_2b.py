"""MOT-KOS-101b: `profil = "tam_otonom"`: iç işler otonom; kişiye yalnız dış eylem, gizli bilgi ve silme."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import ayar as ayarmod
from yolharitasi import koruma, kos, suzgec
from yolharitasi.hata import YhHata

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YAYIN = (
    "- [ ] **7** Sürümü duyur [id:: be-ses-7] ^be-ses-7\n"
    "  - tur:: dis_eylem\n"
    "  - hedef:: ornek.invalid duyuru hesabı\n"
)
SECENEK = ["Evet, öyle yap", "Hayır, öbür yol"]


class ProfilTesti(KasaTesti):
    def profil_ac(self, deger: str = "tam_otonom", ek: str = "") -> None:
        yol = self.kok / ayarmod.AYAR_ADI
        metin = yol.read_text(encoding="utf-8")
        satir = f'[kurallar]\nprofil = "{deger}"{ek}'
        metin = metin.replace("[kurallar]", satir, 1) if "[kurallar]" in metin else f"{metin}\n{satir}\n"
        yol.write_text(metin, encoding="utf-8", newline="\n")
        ayarmod.yukle(self.kok)

    def sor(self, soru: str, **kw: str) -> suzgec.Sonuc:
        return suzgec.suz(self.ayar, soru, "be-ses-2", list(SECENEK), SECENEK[0], **kw)

    def test_profil_yoksa_kisiye_sorulur(self) -> None:
        self.assertEqual(self.ayar.profil, "")
        self.assertEqual(self.sor("Arabellek boyu büyütülsün mü?").karar, "SOR")

    def test_ic_soru_otonom(self) -> None:
        self.profil_ac()
        s = self.sor("Arabellek boyu büyütülsün mü?")
        self.assertEqual((s.karar, s.metin), ("OTONOM", SECENEK[0]))
        self.assertNotEqual(self.harita().madde("be-ses-2").kutu, "?")

    def test_gizli_sorulur(self) -> None:
        self.profil_ac()
        self.assertEqual(self.sor("Gizli anahtar dosyaya yazılsın mı?").karar, "SOR")

    def test_silme_sorulur(self) -> None:
        self.profil_ac()
        self.assertEqual(self.sor("Eski kayıtlar silinsin mi?").karar, "SOR")

    def test_dis_eylem_turu_sorulur(self) -> None:
        self.profil_ac()
        self.assertEqual(self.sor("Duyuru şimdi çıksın mı?", tur="yayin").karar, "SOR")

    def test_geri_donussuz_sorulur(self) -> None:
        self.profil_ac()
        s = suzgec.suz(self.ayar, "Veri taşınsın mı?", "be-ses-2", list(SECENEK), SECENEK[0], geri_donussuz=True)
        self.assertEqual(s.karar, "SOR")

    def test_dis_eylem_maddesi_sorulur_kosu_durmaz(self) -> None:
        self.not_yaz(SES, self.not_metni(SES).rstrip("\n") + "\n" + YAYIN)
        self.profil_ac()
        self.assertIn("BE-SES-7", kos.askiya_al(self.ayar))
        self.assertEqual(self.harita().madde("be-ses-7").kutu, "?")
        self.assertFalse(kos.sonraki(self.ayar, baslat=False, gozetimsiz=True, baglam_denetle=False).startswith("DUR"))
        s = suzgec.suz(self.ayar, "Metin bu haliyle olsun mu?", "be-ses-7", list(SECENEK), SECENEK[0])
        self.assertEqual(s.karar, "SOR")

    def test_kategori_kapisi_kalkar_commit_kurali_kalir(self) -> None:
        self.profil_ac(ek='\nher_zaman_sor = ["commit", "kurulum"]')
        self.assertEqual(self.ayar.kisi_gereken, [])
        self.assertNotIn("kurulum", self.ayar.her_zaman_sor)
        self.assertEqual(koruma.commit_sor_kurali(self.ayar.her_zaman_sor), "commit")

    def test_bilinmeyen_profil_hata(self) -> None:
        with self.assertRaises(YhHata):
            self.profil_ac("yarim_otonom")
