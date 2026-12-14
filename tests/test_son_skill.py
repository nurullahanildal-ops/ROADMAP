"""MOT-BAS-39b: genel denetim aracı (skill) kurulu mu; değilse kurulum onayı kişiye (proje ya da global)."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, elle_yaz
from yolharitasi import cli, hat, islem, olay, sonmadde, suzgec
from yolharitasi.bilgi import karar_yaz
from yolharitasi.hata import YhHata


def skill_yaz(kok: Path, klasor: str = "security-audit", ad: str = "security-audit") -> Path:
    d = kok / klasor
    d.mkdir(parents=True, exist_ok=True)
    y = d / "SKILL.md"
    y.write_text(f"---\nname: {ad}\ndescription: güvenlik denetimi\n---\n", encoding="utf-8")
    return y


class SonSkillTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self.kok.parent / "ev"
        self.ev.mkdir(exist_ok=True)
        yama = mock.patch("pathlib.Path.home", return_value=self.ev)  # kişinin gerçek ~/.claude okunmaz
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        olay.yaz(self.ayar.durum_dizini, "evre_acildi", evre="son")  # MOT-KOS-60d: denetim proje bitince
        m = sonmadde.bul(self.harita(), sonmadde.DENETIM)
        assert m is not None
        self.m = m

    def tanim(self) -> sonmadde.Tanim:
        t = sonmadde.tanim(self.ayar, sonmadde.DENETIM)
        assert t is not None
        return t

    def kapsam_cevapla(self, cevap: str) -> None:
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, cevap)

    def madde(self):  # type: ignore[no-untyped-def]
        return self.harita().madde(self.m.id)

    def test_sablonda_skill_ve_iki_kurulum_komutu(self) -> None:
        t = self.tanim()
        self.assertEqual(t.skill, "security-audit")
        self.assertIn("npx skills add https://github.com/cloudflare/security-audit-skill --skill security-audit", t.kurulum)
        self.assertTrue(t.kurulum_global.startswith(t.kurulum) and t.kurulum_global.endswith(" -g"))

    def test_skill_yeri_proje_kullanici_eklenti(self) -> None:
        self.assertIsNone(sonmadde.skill_yeri(self.ayar, "security-audit"))
        skill_yaz(self.ev / ".claude" / "plugins" / "cache" / "x" / "skills")
        self.assertEqual(sonmadde.skill_yeri(self.ayar, "security-audit")[0], "eklenti")  # type: ignore[index]
        skill_yaz(self.ev / ".claude" / "skills")
        self.assertEqual(sonmadde.skill_yeri(self.ayar, "security-audit")[0], "kullanıcı")  # type: ignore[index]
        y = skill_yaz(self.kok / ".claude" / "skills", klasor="sa", ad="security-audit")  # ad ön bilgiden
        self.assertEqual(sonmadde.skill_yeri(self.ayar, "security-audit"), ("proje", y))

    def test_kurulu_degilse_kurulum_sorusu_her_zaman_kisiye(self) -> None:
        # önceki proje kararı ve otonom kapsam geçmez
        soru, _, _ = sonmadde.kurulum_sorusu(self.tanim())
        karar_yaz(self.ayar, soru, "kurma", "proje", "", "", "kisi")
        y = self.kok / ".yolharitasi.toml"
        y.write_text(
            y.read_text(encoding="utf-8").replace(
                "[kurallar]\n", f'[kurallar]\notonom_kapsam = ["{sonmadde.KURULUM_TURU}"]\n'
            ),
            encoding="utf-8",
            newline="\n",
        )
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        kapsam_karari = self.madde().deger("karar")
        sonuc = islem.basla(self.ayar, self.m.kod, zorla=True)
        self.assertEqual(sonuc.kutu, "?", "kurulum sorusu başlarken kişiye")
        m = self.madde()
        self.assertEqual(m.deger("soru"), soru)
        self.assertIn("npx skills add", soru)
        self.assertIn(" -g", soru)
        self.assertEqual(m.alanlar.get("secenek"), sonmadde.KURULUM_SECENEK)
        self.assertEqual(m.deger("kapsam"), kapsam_karari, "kapsam kararı kaybolmaz")
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn("kurulum sorusu kişide", durum)
        self.assertIn("kapsam: kayıtlı 0 açık + tam denetim", durum)

    def test_proje_cevabi_proje_komutunu_verir_yeniden_sormaz(self) -> None:
        self.kapsam_cevapla("yalnız kayıtlılar")
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, "projeye kur")
        self.assertEqual(islem.basla(self.ayar, self.m.kod, zorla=True).kutu, "/", "bir daha sorulmaz")
        durum = sonmadde.denetim_durumu(self.ayar)
        t = self.tanim()
        self.assertIn(f"kur: {t.kurulum}  (", durum)
        self.assertNotIn(t.kurulum_global, durum)
        self.assertIn("kapsam: yalnız kayıtlılar", durum)
        self.assertIn("kayıtlı açıklar doğrulanır", durum)
        # kişi kurdu: araç bulunur, sıradaki istem
        skill_yaz(self.kok / ".claude" / "skills")
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn("denetim aracı kurulu: security-audit (proje:", durum)
        self.assertIn("yh guvenlik paket", durum)

    def test_global_ve_kurma_cevabi(self) -> None:
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, "global kur (tüm projeler)")
        self.assertIn(f"kur: {self.tanim().kurulum_global}", sonmadde.denetim_durumu(self.ayar))
        self.assertEqual(
            [sonmadde.kurulum_secimi(s) for s in sonmadde.KURULUM_SECENEK], ["proje", "global", "kurma"]
        )

    def test_kurma_cevabi_arac_siz_dogrulama(self) -> None:
        self.kapsam_cevapla("yalnız kayıtlılar")
        islem.basla(self.ayar, self.m.kod, zorla=True)
        suzgec.cevap(self.ayar, self.m.kod, sonmadde.KURULUM_SECENEK[2])
        self.assertEqual(self.madde().kutu, " ", "kurma onay sayılır, madde açılır")
        durum = sonmadde.denetim_durumu(self.ayar)
        self.assertIn("kişi kurmadı", durum)
        self.assertIn("araçsız", durum)

    def test_kuruluysa_sorulmaz(self) -> None:
        skill_yaz(self.ev / ".claude" / "skills")
        self.kapsam_cevapla("kayıtlı 0 açık + tam denetim")
        self.assertEqual(islem.basla(self.ayar, self.m.kod, zorla=True).kutu, "/")
        self.assertIsNone(self.madde().deger("kapsam"))
        self.assertIn("denetim aracı kurulu: security-audit (kullanıcı:", sonmadde.denetim_durumu(self.ayar))

    def test_atla_kurulum_sormaz(self) -> None:
        self.kapsam_cevapla("atla")
        self.assertEqual(islem.basla(self.ayar, self.m.kod, zorla=True).kutu, "/")
        self.assertIn("kişi denetimi atladı", sonmadde.denetim_durumu(self.ayar))

    def test_sor_komutu_kurulum_sorar_ve_cli(self) -> None:
        self.kapsam_cevapla("yalnız kayıtlılar")
        # madde [ ]: durum başlarken sorulacağını söyler
        self.assertIn("başlarken kurulum onayı", sonmadde.denetim_durumu(self.ayar))
        from yolharitasi.bicim import kutu_degistir

        m = self.madde()
        kutu_degistir(m.alan.satirlar, m, "/")  # başlamış ama sorulmamış (eski kayıt)
        elle_yaz(m.alan.yol, m.alan.satirlar)
        self.assertIn("yh guvenlik denetim sor", sonmadde.denetim_durumu(self.ayar))
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "guvenlik", "denetim", "sor"])
        self.assertIn("kurulum sorusu kişiye", cikti.getvalue())
        self.assertEqual(self.madde().kutu, "?")
        suzgec.cevap(self.ayar, self.m.kod, "projeye kur")
        islem.basla(self.ayar, self.m.kod, zorla=True)
        with self.assertRaises(YhHata):
            sonmadde.sor(self.ayar)  # sorulacak soru kalmadı

    def test_skill_varsa_komut_gerekli(self) -> None:
        y = self.kok / ".yolharitasi.toml"
        ek = '\n[[son_madde]]\nkod = "k"\nbaslik = "B"\nskill = "s"\n'
        y.write_text(y.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")
        with self.assertRaises(YhHata):
            sonmadde.tanimlar(self.ayar)
