from __future__ import annotations

import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ekip, hazirla, islem


class HazirlaTesti(KasaTesti):
    def _sorun(self, madde: str, baslik: str, tur: str, sinif: str) -> str:
        r = islem.sorun(self.ayar, madde, baslik, tur, sinif=sinif)
        return str(r["sorun"])

    def test_hata_bagimlilik_buyuk_p0_madde(self) -> None:
        a = self._sorun("be-ses-2", "kayıt bozuk", "engel", "hata")
        b = self._sorun("ui-ajn-2b", "önce liste", "engel", "bagimlilik")
        c = self._sorun("be-ses-3", "çok büyük", "engel", "buyuk")
        plan = hazirla.sorunlari_planla(self.ayar)
        self.assertEqual({p.sorun for p in plan}, {a, b, c})
        h = self.harita()
        for p in plan:
            self.assertTrue(p.yeni)
            cm = h.madde(p.madde)
            self.assertEqual(cm.deger("oncelik"), "P0")
            self.assertTrue(cm.baslik.startswith("Çözüm:"))
            self.assertEqual(h.sorunlar[p.sorun].cozum, cm.id)
        self.assertIn(plan[0].madde.lower(), h.madde("be-ses-2").bagimli)

    def test_ikinci_calistirma_yinelemez(self) -> None:
        self._sorun("be-ses-2", "kayıt bozuk", "engel", "hata")
        ilk = hazirla.sorunlari_planla(self.ayar)
        n = len(self.harita().maddeler)
        self.assertEqual(len(ilk), 1)
        self.assertEqual(hazirla.sorunlari_planla(self.ayar), [])
        self.assertEqual(len(self.harita().maddeler), n)

    def test_var_olan_cozum_yinelenmez(self) -> None:
        r = islem.sorun(self.ayar, "be-ses-2", "kayıt bozuk", "engel", cozum="yeni")
        n = len(self.harita().maddeler)
        self.assertEqual(hazirla.sorunlari_planla(self.ayar), [])
        self.assertEqual(len(self.harita().maddeler), n)
        self.assertTrue(r["cozum"])

    def test_dis_ve_karar_dokunulmaz(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "kurulu değil", "dis", bekle="kurulum", sinif="dis")
        islem.sorun(self.ayar, "be-ses-3", "hangisi", "karar", sinif="kapi")
        n = len(self.harita().maddeler)
        self.assertEqual(hazirla.sorunlari_planla(self.ayar), [])
        self.assertEqual(len(self.harita().maddeler), n)

    def test_kuru_calisma_yazmaz(self) -> None:
        self._sorun("be-ses-2", "kayıt bozuk", "engel", "hata")
        n = len(self.harita().maddeler)
        plan = hazirla.sorunlari_planla(self.ayar, uygula=False)
        self.assertEqual(len(plan), 1)
        self.assertEqual(len(self.harita().maddeler), n)

    def test_dis_tek_satir_hatirlatma_yeni_sorun_acmaz(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "git-town kurulu değil", "dis", bekle="kurulum", sinif="dis")
        islem.sorun(self.ayar, "be-ses-3", "hangisi", "karar", sinif="kapi")
        n = len(self.harita().maddeler)
        ns = len(self.harita().sorunlar)
        satir = hazirla.dis_satiri(self.ayar)
        self.assertEqual(len(satir.splitlines()), 1)
        self.assertIn("senden bekleyen", satir)
        self.assertIn("git-town", satir)
        self.assertNotIn("hangisi", satir)
        self.assertEqual(hazirla.sorunlari_planla(self.ayar), [])
        self.assertEqual(len(self.harita().maddeler), n)
        self.assertEqual(len(self.harita().sorunlar), ns)

    def _git(self, *argv: str) -> None:
        kimlik = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.kok), *kimlik, *argv], check=True, capture_output=True)

    def test_ci_bekleyen_dis_sorunda_yerelde_kalan_is_soylenir(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "CI koşusu yok", "dis", sinif="dis")
        self.assertNotIn("yalnız bu bilgisayarda", hazirla.dis_satiri(self.ayar))  # depo / uzak dal yok
        self._git("init", "-q", "-b", "main")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "ilk")
        self._git("update-ref", "refs/remotes/origin/main", "HEAD")
        (self.ayar.harita / "not.md").write_text("x", encoding="utf-8")  # harita notu sayılmaz
        self.assertEqual(hazirla.yerelde_kalan(self.ayar), "")
        (self.kok / "duzeltme.py").write_text("x = 1\n", encoding="utf-8")
        self.assertIn("1 commit'siz dosya", hazirla.dis_satiri(self.ayar))
        self._git("add", "duzeltme.py")
        self._git("commit", "-q", "-m", "düzeltme")
        satir = hazirla.dis_satiri(self.ayar)
        self.assertIn("1 itilmemiş commit", satir)
        self.assertEqual(len(satir.splitlines()), 1)

    def test_ci_ile_ilgisiz_dis_sorunda_git_notu_yok(self) -> None:
        islem.sorun(self.ayar, "be-ses-2", "git-town kurulu değil", "dis", sinif="dis")
        with mock.patch.object(hazirla, "yerelde_kalan", return_value="1 itilmemiş commit") as y:
            self.assertNotIn("itilmemiş", hazirla.dis_satiri(self.ayar))
        y.assert_not_called()

    def test_dis_yoksa_satir_bos(self) -> None:
        self._sorun("be-ses-2", "kayıt bozuk", "engel", "hata")
        self.assertEqual(hazirla.dis_satiri(self.ayar), "")

    def test_ayni_dis_sorun_ikinci_kez_acilmaz(self) -> None:
        a = islem.sorun(self.ayar, "be-ses-2", "git-town kurulu değil", "dis", sinif="dis")
        ns = len(self.harita().sorunlar)
        b = islem.sorun(self.ayar, "be-ses-2", "git-town kurulu değil", "dis", sinif="dis")
        self.assertEqual(a["sorun"], b["sorun"])
        self.assertEqual(len(self.harita().sorunlar), ns)
        self.assertEqual(len(hazirla.dis_bekleyenler(self.ayar)), 1)

    def _ders(self, ad: str, yakala: str, taslak: bool = False) -> None:
        yol = self.kok / ".yolharitasi.toml"
        if "hafiza" not in yol.read_text(encoding="utf-8"):
            ek = '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n'
            yol.write_text(yol.read_text(encoding="utf-8") + ek, encoding="utf-8")
        (self.kok / "yol-haritasi" / "hafiza").mkdir(exist_ok=True)
        ust = "---\ntaslak: evet\n---\n" if taslak else ""
        self.not_yaz(f"hafiza/{ad}.md", f"{ust}# {ad}\n\n## Belirti\nb\n\n## Nasıl yakalanır\n{yakala}\n")

    def test_ders_karsiliksiz_p1_bir_kez(self) -> None:
        self._ders("ders-bir", "kos zincirinde ilk çağrı reddi; BE-SES-2")
        plan = hazirla.dersleri_planla(self.ayar)
        self.assertEqual([p.sorun for p in plan], ["ders-bir"])
        m = self.harita().madde(plan[0].madde)
        self.assertEqual(m.deger("oncelik"), "P1")
        self.assertEqual(m.alanlar["ders"], ["ders-bir"])
        self.assertEqual(hazirla.dersleri_planla(self.ayar), [])
        self.assertEqual(len([x for x in self.harita().maddeler.values() if x.alanlar.get("ders")]), 1)

    def test_ders_karsiligi_var_ya_da_taslak_atlanir(self) -> None:
        (self.kok / "tests").mkdir()
        (self.kok / "tests" / "test_x.py").write_text("def test_ornek_onlem(): pass\n", encoding="utf-8")
        self._ders("ders-var", "`test_ornek_onlem` kırılır")
        self._ders("ders-taslak", "kimse bilmiyor", taslak=True)
        self._ders("ders-yok", "")
        self.assertEqual(hazirla.dersleri_planla(self.ayar), [])

    def test_ders_kuru_calisma_yazmaz(self) -> None:
        self._ders("ders-bir", "gözle")
        n = len(self.harita().maddeler)
        self.assertEqual(len(hazirla.dersleri_planla(self.ayar, uygula=False)), 1)
        self.assertEqual(len(self.harita().maddeler), n)

    def test_ders_maddesini_ekip_uyesi_acmaz_ana_acar(self) -> None:
        """İki makine aynı dersi ayrı ayrı planlayınca aynı kodlu madde iki kez açılıyordu (EKO-KSF-16)."""
        self._ders("ders-bir", "gözle")
        n = len(self.harita().maddeler)
        with mock.patch.object(ekip, "makine_rolu", return_value="uye"):
            self.assertEqual(hazirla.dersleri_planla(self.ayar), [])
            self.assertEqual(hazirla.dersleri_planla(self.ayar, uygula=False), [])
        self.assertEqual(len(self.harita().maddeler), n)
        with mock.patch.object(ekip, "makine_rolu", return_value="ana"):
            self.assertEqual([p.sorun for p in hazirla.dersleri_planla(self.ayar)], ["ders-bir"])
        self.assertEqual(len(self.harita().maddeler), n + 1)

    def _devret(self, azami: int) -> tuple[str, int, list[str]]:
        from yolharitasi import kos

        komutlar: list[list[str]] = []

        def baslat(komut, gunluk):  # type: ignore[no-untyped-def]
            komutlar.append(komut)
            return 77

        once = hazirla._kos_sirasi(self.ayar)[:azami]
        s = kos.devret(self.ayar, azami=azami, baslat=baslat)
        return s, int(komutlar[0][komutlar[0].index("--azami") + 1]), once

    def test_sinirli_kosuda_hazirlik_hedefleri_disari_itmez(self) -> None:
        self._sorun("be-ses-2", "çöktü", "engel", "hata")
        s, azami, once = self._devret(1)
        self.assertEqual(len(once), 1)
        sonra = hazirla._kos_sirasi(self.ayar)
        self.assertGreater(azami, 1, s)
        self.assertLessEqual(set(once), set(sonra[:azami]))
        self.assertIn(f"sınır 1 → {azami}", s)

    def test_sinirli_kosuda_yeni_madde_yoksa_sinir_ayni(self) -> None:
        hazirla.baslangic(self.ayar)  # ilk sıralama yapılmış olsun
        s, azami, _ = self._devret(1)
        self.assertEqual(azami, 1, s)
        self.assertNotIn("sınır", s)

    def test_devret_baslangic_sorun_maddesi_acar_ve_siralar(self) -> None:
        from yolharitasi import kos

        self._sorun("be-ses-2", "çöktü", "engel", "hata")
        baslatilan: list[list[str]] = []

        def baslat(komut, gunluk):  # type: ignore[no-untyped-def]
            baslatilan.append(komut)
            return 77

        s = kos.devret(self.ayar, baslat=baslat)
        self.assertTrue(s.startswith("DEVREDİLDİ pid 77"), s)
        self.assertIn("hazırlık: 1 sorun + 0 ders maddesi", s)
        self.assertEqual(len(baslatilan), 1)
        self.assertEqual(hazirla.sorunlari_planla(self.ayar), [])

