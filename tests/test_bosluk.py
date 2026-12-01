"""Yarım projede boşluk analizi (MOT-BAS-2e): hat aşamaları ↔ var olan, yalnız eksikler sorulur."""

from __future__ import annotations

import contextlib
import io
import subprocess

from tests.ornek import AYAR, KasaTesti
from yolharitasi import bosluk, faktor, islem
from yolharitasi.bilgi import karar_yaz
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata


class BoslukTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str = "x = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def proje(self) -> None:
        """Python yarım projesi: README amacı, kod, testler `test/` altında, arayüz dosyası yok."""
        self.yaz("README.md", "# Sayaç\n\nKomut satırında adım sayan küçük bir araç.\n")
        self.yaz("sayac/ana.py")
        self.yaz("sayac/yardim.py")
        self.yaz("test/test_ana.py", "def test_a():\n    pass\n")
        self.yaz("test/test_yardim.py", "def test_b():\n    pass\n")
        self.tarif('test = "python -m unittest discover -s test"')

    def tarif(self, *satir: str) -> None:
        metin = AYAR + "\n[tarif]\n" + "\n".join(satir) + "\n"
        (self.kok / ".yolharitasi.toml").write_text(metin, encoding="utf-8", newline="\n")

    def asama(self, an: bosluk.Analiz, kod: str) -> bosluk.Asama:
        return next(a for a in an.asamalar if a.kod == kod)

    def cli(self, *arg: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue()

    def test_her_asama_durumlu_yalniz_kisi_gerekenler_sorulur(self) -> None:
        self.proje()
        an = bosluk.analiz(self.ayar)
        kodlar = [a.kod for a in an.asamalar]
        self.assertEqual(kodlar[0], "amac")
        self.assertEqual(kodlar[-1], "kapanis", "şablonun bütün aşamaları sırayla")
        self.assertEqual(len(kodlar), 15)  # 40b planlar, 37 güvenlik
        self.assertTrue(all(a.durum in bosluk.DURUMLAR for a in an.asamalar))
        amac = self.asama(an, "amac")
        self.assertEqual(amac.durum, "kısmen")
        self.assertEqual(amac.konu, "amac")
        self.assertIn("adım sayan", amac.oneri, "README adayı öneri olur, kişi doğrular")
        kar = self.asama(an, "kararlar")
        self.assertIn("dil: koddan Python", " ".join(kar.kanit), "koddan okunan karar sorulmaz")
        self.assertIn("tasarim: arayüz dosyası yok", " ".join(kar.kanit))
        self.assertEqual(kar.konu, "altyapi", "yalnız eksik konu sorulur")
        self.assertEqual(self.asama(an, "kapanis").durum, "sonra")
        self.assertEqual(self.asama(an, "skill").soru, "", "skill denetimini Claude yapar, soru değil")
        self.assertTrue(self.asama(an, "skill").ajan)
        self.assertEqual(sorted(a.kod for a in an.sorulacak), ["amac", "hesap", "kararlar"])
        cikti = bosluk.metin(an)
        self.assertIn("Kişiye: 3 soru", cikti)
        self.assertLessEqual(len(cikti), bosluk.CIKTI_SINIR)

    def test_karar_varsa_sorulmaz_soru_sayisi_duser(self) -> None:
        self.proje()
        once = len(bosluk.analiz(self.ayar).sorulacak)
        karar_yaz(self.ayar, "Amaç?", "Adım sayan araç", "proje", "", "amac", "kisi")
        karar_yaz(self.ayar, "Altyapı?", "yerel, dosya", "proje", "", "altyapi", "kisi")
        karar_yaz(self.ayar, "Hesap?", "hesap yok", "proje", "", "hesap", "kisi")
        an = bosluk.analiz(self.ayar)
        self.assertEqual(an.sorulacak, [])
        self.assertLess(len(an.sorulacak), once)
        amac = self.asama(an, "amac")
        self.assertEqual(amac.durum, "kısmen", "kilometre taşı yok")
        self.assertIn("kilometre", amac.ajan)
        self.assertEqual(self.asama(an, "hesap").durum, "var")

    def test_celiski_varsayilan_mevcut_ve_maliyet(self) -> None:
        self.proje()
        self.tarif('test = "pytest -q"', 'lint = "uvx ruff check ."')
        an = bosluk.analiz(self.ayar)
        cel = {(c.asama, c.konu): c for c in an.celiskiler}
        t = cel[("test", "test")]
        self.assertEqual(t.mevcut, "`pytest -q`", "varsayılan mevcut komut")
        self.assertIn("unittest", t.oneri)
        self.assertIn("2 test dosyası", t.maliyet)
        self.assertNotIn(("test", "lint"), cel, "uvx ruff ↔ ruff aynı araç: çelişki değil")
        d = cel[("duzen", "tests")]
        self.assertEqual(d.mevcut, "test/")
        self.assertIn("2 dosya taşınır", d.maliyet)
        cikti = bosluk.metin(an)
        self.assertIn("varsayılan mevcut", cikti)
        self.assertNotIn("tests", " ".join(a.konu for a in an.sorulacak), "çelişki sorulmaz")

    def test_arac_sarici_atilir(self) -> None:
        for komut, beklenen in [
            ("uvx ruff check .", "ruff"),
            ("py -3.12 -m unittest discover -s tests", "unittest"),
            ("python -m unittest", "unittest"),
            ("npx jest", "jest"),
            ("`mypy src`", "mypy"),
            ("", ""),
        ]:
            self.assertEqual(bosluk.arac(komut), beklenen, komut)

    def test_sor_tek_turda_cocuk_madde_yeniden_acmaz(self) -> None:
        self.proje()
        karar_yaz(self.ayar, "Altyapı?", "yerel", "proje", "", "altyapi", "kisi")
        an = bosluk.analiz(self.ayar)
        y = bosluk.sor(self.ayar, an, "be-ses-2")
        self.assertEqual(len(y["soru"]), 2, "amac + hesap; altyapı kararı var, kararlar aşaması sorulmaz")
        h = self.harita()
        for kimlik in y["soru"]:
            m = h.madde(kimlik)
            self.assertEqual(m.kutu, "?")
            self.assertEqual(m.ust.id if m.ust else "", "be-ses-2")
            self.assertTrue(m.alanlar["ice"][0].startswith(bosluk.ANAHTAR_ON))
            self.assertTrue(m.deger("soru"))
        self.assertIn("adım sayan", h.madde(y["soru"][0]).deger("oneri"))
        iki = bosluk.sor(self.ayar, bosluk.analiz(self.ayar), "be-ses-2")
        self.assertEqual(iki["soru"], [])
        self.assertEqual(sorted(iki["acik"]), sorted(y["soru"]), "var olan çocuk yeniden açılmaz")
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])

    def test_sor_onceki_karar_cevap_bitmis_dugum_hata(self) -> None:
        self.proje()
        karar_yaz(self.ayar, "Projenin amacı bu tek cümle mi?", "Adım sayar", "proje", "", "amac", "kisi")
        an = bosluk.analiz(self.ayar)
        self.assertNotIn("amac", [a.kod for a in an.sorulacak])
        with self.assertRaises(YhHata):
            bosluk.sor(self.ayar, an, "be-ses-1")  # [x]
        kod, cikti = self.cli("yarim", "bosluk")
        self.assertEqual(kod, 0)
        self.assertIn("# Boşluk analizi", cikti)
        with self.assertRaises(YhHata):
            bosluk.calistir(self.ayar, True, None)
        # konusuz ama aynı soruya verilmiş karar: süzgeç bulur, çocuk madde açılmaz
        hesap = next(a for a in an.sorulacak if a.kod == "hesap")
        karar_yaz(self.ayar, hesap.soru, "hesap yok", "proje", "", "", "kisi")
        sayi = len(self.harita().maddeler)
        y = bosluk.sor(self.ayar, bosluk.analiz(self.ayar), "be-ses-2")
        self.assertIn("hesap", y["cevap"])
        self.assertNotIn("hesap", " ".join(self.harita().madde(k).baslik for k in y["soru"]))
        self.assertEqual(len(self.harita().maddeler), sayi + len(y["soru"]), "CEVAP olan boşluğa madde açılmaz")

    def test_salt_okuma_projeye_yazmaz(self) -> None:
        self.proje()
        subprocess.run(["git", "init", "-q"], cwd=self.kok, check=True)

        def durum() -> list[str]:
            r = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=self.kok, capture_output=True, text=True,
                encoding="utf-8", errors="replace")
            return [s for s in r.stdout.splitlines() if "/onbellek/" not in s]  # motor önbelleği (profil), git dışı

        once = durum()
        harita = {p: p.read_bytes() for p in (self.kok / "yol-haritasi").rglob("*.md")}
        kod, _ = self.cli("yarim", "bosluk")
        self.assertEqual(kod, 0)
        self.assertEqual(once, durum())
        self.assertEqual(harita, {p: p.read_bytes() for p in (self.kok / "yol-haritasi").rglob("*.md")})

    def plan_yaz(self, f: str, onayla: bool = True) -> None:
        govde = f"# {f}\n\n## Karar\n\n{f} kararı.\n"
        imza = f"imza: {faktor.govde_imzasi(govde)}\n" if onayla else ""
        yol = faktor.plan_yolu(self.ayar, f)
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(f"---\ntur: plan\nfaktor: {f}\n{imza}---\n{govde}", encoding="utf-8", newline="\n")

    def test_planlar_asamasi_eksik_kismen_var(self) -> None:
        """MOT-BAS-41b: eksik adım denetimi plan aşamasını tanır; kişiye sorulmaz, onay `yh hat planlar sor`da."""
        self.proje()
        kodlar = faktor.kodlar(self.ayar)
        self.assertEqual(kodlar, ("mimari", "teknoloji", "backend", "uiux"))
        a = self.asama(bosluk.analiz(self.ayar), "planlar")
        self.assertEqual((a.durum, a.soru), ("eksik", ""), "plan yok: eksik, soru değil Claude işi")
        self.assertIn("yh hat planlar ekle --sablon", a.ajan)
        self.assertIn("yh hat planlar yarim", a.ajan, "yarım projede bulgu dolumu önerilir")

        self.plan_yaz("mimari", onayla=False)
        a = self.asama(bosluk.analiz(self.ayar), "planlar")
        self.assertEqual(a.durum, "kısmen")
        self.assertIn("mimari (taslak)", " ".join(a.kanit))
        self.assertIn("yh hat planlar sor", a.ajan)

        for f in kodlar[:3]:
            self.plan_yaz(f)
        islem.ekle(self.ayar, "BE-SES", "Faktör planı: UI/UX (gerekmez)", alanlar={"faktor": "uiux", "gec": "arayüz yok"})
        a = self.asama(bosluk.analiz(self.ayar), "planlar")
        self.assertEqual(a.durum, "var", "onaylı + geçilen faktör: aşama tamam")
        self.assertIn("uiux (geçildi: arayüz yok)", " ".join(a.kanit))
        self.assertEqual(a.ajan, "")
        self.assertNotIn("planlar", [x.kod for x in bosluk.analiz(self.ayar).sorulacak])

        yol = faktor.plan_yolu(self.ayar, "backend")
        metin = yol.read_text(encoding="utf-8").replace("kararı", "yeni kararı")
        yol.write_text(metin, encoding="utf-8", newline="\n")
        a = self.asama(bosluk.analiz(self.ayar), "planlar")
        self.assertEqual(a.durum, "kısmen", "onaydan sonra değişen plan tamam sayılmaz")
        self.assertIn("backend (degisti)", " ".join(a.kanit))
        self.assertIn("yeniden onay", a.ajan)
