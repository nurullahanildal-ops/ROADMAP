"""MOT-BAS-39a: son evre maddesi şablondan; kapsam sorusu başlarken her zaman kişiye."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import cli, hat, islem, olay, sonmadde, suzgec
from yolharitasi.bilgi import karar_yaz
from yolharitasi.hata import YhHata
from yolharitasi.sira import bekleme_nedeni, evre_degeri


class SonMaddeTesti(KasaTesti):
    def hat_kur(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")

    def evre_ac(self) -> None:  # MOT-KOS-60d: denetim akışı yalnız son evre kapısı açıkken yürür
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")

    def denetim(self):  # type: ignore[no-untyped-def]
        m = sonmadde.bul(self.harita(), sonmadde.DENETIM)
        self.assertIsNotNone(m, "denetim maddesi açılmadı")
        return m

    def test_sablonda_denetim_maddesi_uc_kapsam(self) -> None:
        t = sonmadde.tanim(self.ayar, sonmadde.DENETIM)
        assert t is not None
        self.assertIn("{acik}", t.soru)
        self.assertEqual(len(t.secenek), 3)
        self.assertEqual(t.oneri, t.secenek[0], "öneri önde: kayıtlı açıklar + tam denetim")
        self.assertEqual([sonmadde.kapsam(s) for s in t.secenek], ["tam", "kayitli", "atla"])

    def test_hat_kur_son_evre_maddesi_acar_sirada_sonda_bekler(self) -> None:
        self.hat_kur()
        h = self.harita()
        m = self.denetim()
        self.assertEqual(m.alan.kod, "BE-HAT")
        self.assertIsNone(m.ust, "hat aşaması değil, alanın üst düzey maddesi")
        self.assertEqual(evre_degeri(h, m), "son")
        neden = bekleme_nedeni(h, m) or ""
        self.assertTrue(neden, "kod kapısı / son evre kapısı bekletir")
        self.assertIn("güvenlik", m.baslik.lower())
        sonmadde.ac(self.ayar, "BE-HAT")
        sayi = sum(1 for x in self.harita().maddeler.values() if x.deger("sonmadde") == sonmadde.DENETIM)
        self.assertEqual(sayi, 1, "yeniden açılmaz")

    def test_proje_bos_liste_acmaz(self) -> None:
        y = self.kok / ".yolharitasi.toml"
        y.write_text(y.read_text(encoding="utf-8").replace("bicim = 1\n", "bicim = 1\nson_madde = []\n"), encoding="utf-8")
        self.hat_kur()
        self.assertIsNone(sonmadde.bul(self.harita(), sonmadde.DENETIM))
        with self.assertRaises(YhHata):
            sonmadde.denetim_durumu(self.ayar)

    def test_basla_kapsam_sorusu_her_zaman_kisiye(self) -> None:
        self.hat_kur()
        self.evre_ac()
        m = self.denetim()
        for d in ("Açık 1", "Açık 2"):
            islem.sorun(self.ayar, m.id, d, "guvenlik", ciddiyet="orta", belirti="a.py:1: deneme")
        t = sonmadde.tanim(self.ayar, sonmadde.DENETIM)
        assert t is not None
        soru, _, _ = sonmadde.soru_metni(self.harita(), t)
        self.assertIn("2", soru)
        # aynı soruya önceki proje kararı ve otonom kapsam: ikisi de geçmez
        karar_yaz(self.ayar, soru, "atla", "proje", "", "", "kisi")
        y = self.kok / ".yolharitasi.toml"
        y.write_text(
            y.read_text(encoding="utf-8").replace("[kurallar]\n", f'[kurallar]\notonom_kapsam = ["{sonmadde.SORU_TURU}"]\n'),
            encoding="utf-8",
            newline="\n",
        )
        sonuc = islem.basla(self.ayar, m.kod, zorla=True)
        self.assertEqual(sonuc.kutu, "?", "başlarken kişiye")
        mm = self.harita().madde(m.id)
        self.assertEqual(mm.deger("soru"), soru)
        self.assertEqual(mm.alanlar.get("secenek"), ["kayıtlı 2 açık + tam denetim", "yalnız kayıtlılar", "atla"])
        self.assertIn("kişide", sonmadde.denetim_durumu(self.ayar))
        # kişi cevaplar: karar yazılır, madde açılır; yeniden başlarken bir daha sorulmaz
        suzgec.cevap(self.ayar, m.kod, "yalnız kayıtlılar")
        # denetim aracı projede kurulu: kurulum sorusu (MOT-BAS-39b) çıkmaz
        sk = self.kok / ".claude" / "skills" / "security-audit"
        sk.mkdir(parents=True)
        (sk / "SKILL.md").write_text("---\nname: security-audit\ndescription: denetim\n---\n", encoding="utf-8")
        sonuc = islem.basla(self.ayar, m.kod, zorla=True)
        self.assertEqual(sonuc.kutu, "/")
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn("kapsam: yalnız kayıtlılar", durum)
        self.assertIn("kayıtlı açıklar doğrulanır", durum)

    def test_atla_kapanis_kaniti_onerir(self) -> None:
        self.hat_kur()
        self.evre_ac()
        m = self.denetim()
        islem.basla(self.ayar, m.kod, zorla=True)
        suzgec.cevap(self.ayar, m.kod, "atla")
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn(f'yh bitti {m.kod} --kanit "kişi: atla K-', durum)

    def test_baska_madde_basla_sormaz(self) -> None:
        self.hat_kur()
        ilk = next(x for x in self.harita().maddeler.values() if x.deger("asama") == "amac")
        self.assertEqual(islem.basla(self.ayar, ilk.kod).kutu, "/")

    def test_denetim_yoksa_acar_ve_sor_komutu(self) -> None:
        islem.alan_ac(self.ayar, "BE-YAR", "Yarım", "BE")
        self.evre_ac()
        with self.assertRaises(YhHata):
            sonmadde.denetim_durumu(self.ayar)  # hat yok, alan yok
        self.assertIn("açıldı", sonmadde.denetim_durumu(self.ayar, "BE-YAR"))
        m = self.denetim()
        self.assertEqual(m.alan.kod, "BE-YAR")
        self.assertIn("başlarken", sonmadde.denetim_durumu(self.ayar))
        with self.assertRaises(YhHata):
            sonmadde.sor(self.ayar)  # başlamadı
        islem.basla(self.ayar, m.kod, zorla=True)
        self.assertEqual(self.harita().madde(m.id).kutu, "?")

    def test_cli_guvenlik_denetim(self) -> None:
        self.hat_kur()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "guvenlik", "denetim"])
        self.assertIn("genel güvenlik denetimi", cikti.getvalue())
