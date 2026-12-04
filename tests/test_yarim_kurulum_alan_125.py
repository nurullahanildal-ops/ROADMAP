"""MOT-BAS-125: yarım hat kurulum düğümü kendi alanında açılır; dependsOn yalnız hat adımları; güvenlik çözümleri aynı alanda."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import islem, yarim
from yolharitasi.guvenlik import yarim_hedef


class KurulumAlanTesti(KasaTesti):
    def test_ilk_alana_dusmez_kendi_alaninda_acilir(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        m = self.harita().madde(kod)
        self.assertTrue(m.alan.kod.endswith("-YARIM"), m.alan.kod)
        self.assertNotIn(m.alan.kod, ("UI-AJN", "BE-SES", "GUV-ONY"))
        self.assertEqual(m.alan.baslik, yarim.KURULUM_ALAN_ADI)

    def test_kisi_kategorisine_dusmez(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        m = self.harita().madde(kod)
        self.assertFalse(m.alan.kod.startswith("GUV-"), m.alan.kod)

    def test_yonetim_kategorisi_varsa_o_secilir(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8").replace(
            '[[kategori]]\nkod = "UI"', '[[kategori]]\nkod = "YON"\nad = "Yönetim ve kararlar"\n\n[[kategori]]\nkod = "UI"'
        )
        t.write_text(metin, encoding="utf-8", newline="\n")
        kod = yarim.kurulum_dugumu(self.ayar)
        m = self.harita().madde(kod)
        self.assertEqual(m.alan.kod, "YON-YARIM")

    def test_ikinci_cagri_ayni_dugum_tek_alan(self) -> None:
        a = yarim.kurulum_dugumu(self.ayar)
        b = yarim.kurulum_dugumu(self.ayar)
        self.assertEqual(a, b)
        self.assertEqual({n.kod for n in self.harita().notlar if n.kod.endswith("-YARIM")}, {self.harita().madde(a).alan.kod})

    def test_var_olan_yarim_alani_kullanilir(self) -> None:
        islem.alan_ac(self.ayar, "BE-YARIM", "Önceden açılmış", "BE")
        kod = yarim.kurulum_dugumu(self.ayar)
        m = self.harita().madde(kod)
        self.assertEqual(m.alan.kod, "BE-YARIM")

    def test_dependson_yalniz_hat_adimlari(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        h = self.harita()
        m = h.madde(kod)
        self.assertEqual(m.bagimli, [])
        adimlar = {c.id for c in m.cocuklar if c.deger("hat") == "yarim"}
        self.assertEqual(len(adimlar), len(yarim.SIRA))
        for c in m.cocuklar:
            self.assertEqual(c.alan.kod, m.alan.kod)
            self.assertTrue(set(c.bagimli) <= adimlar, (c.kod, c.bagimli))

    def test_dugume_acilan_engelin_cozumu_bag_olmaz(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        r = islem.sorun(self.ayar, kod, "Taban test kırmızı: npm test", "engel", cozum="yeni", alan="BE-SES", belirti="x")
        h = self.harita()
        m, c = h.madde(kod), h.madde(r["cozum"])
        self.assertEqual(c.alan.kod, "BE-SES")  # çözüm kodun alanında kalır
        self.assertEqual(m.bagimli, [])  # alakasız bağ yok
        self.assertEqual(m.kutu, "!")
        islem.bitti(self.ayar, c.id, "test 1/1")
        self.assertEqual(self.harita().madde(kod).kutu, " ")  # sorun kapanınca düğüm yine açılır

    def test_baska_maddede_engel_bagi_surer(self) -> None:
        r = islem.sorun(self.ayar, "UI-AJN-1", "Kırık", "engel", cozum="yeni", belirti="x")
        self.assertIn(self.harita().madde(r["cozum"]).id, self.harita().madde("UI-AJN-1").bagimli)

    def test_guvenlik_cozumu_kurulumla_ayni_alanda(self) -> None:
        kod = yarim.kurulum_dugumu(self.ayar)
        hedef = yarim_hedef(self.harita(), kod)
        r = islem.sorun(self.ayar, hedef.id, "Gizli anahtar", "guvenlik", ciddiyet="kritik", belirti="a.py: anahtar")
        h = self.harita()
        self.assertEqual(h.madde(r["cozum"]).alan.kod, h.madde(kod).alan.kod)
        self.assertEqual(h.madde(kod).bagimli, [])
