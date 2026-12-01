"""MOT-HRT-33a (F-0026): commit önerisi: madde başına grup + ileti, sahipsiz grup, gizli dosya engeli; salt okuma."""

from __future__ import annotations

import contextlib
import io
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import gizlilik, gonder
from yolharitasi.cli import main


class GonderTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # makineye bağlı terimler (çalışma dizini adı vb.) testi etkilemesin; ev yolu denetimi `ev_adi` ile sürer
        yama = mock.patch("yolharitasi.gizlilik.terimler", return_value={"gizlisozcuk"})
        yama.start()
        self.addCleanup(yama.stop)
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("config", "core.autocrlf", "false")
        self.yaz("cekirdek/ilk.txt", "a\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> str:
        r = subprocess.run(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def yaz(self, yol: str, icerik: str) -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def bagla(self, ek: str) -> None:
        """be-ses-3'e ek dosya yolları (`dosyalar::`)."""
        yol = self.kok
        for p in (self.kok / "yol-haritasi").rglob("*.md"):
            if "dosyalar:: çekirdek/ses.py" in p.read_text(encoding="utf-8"):
                yol = p
        t = yol.read_text(encoding="utf-8")
        yeni = t.replace("dosyalar:: çekirdek/ses.py", f"dosyalar:: çekirdek/ses.py, {ek}")
        yol.write_text(yeni, encoding="utf-8", newline="\n")

    def test_madde_grubu_sahipsiz_ve_gizli(self) -> None:
        self.bagla("ses/")
        self.yaz("çekirdek/ses.py", "x = 1\n")
        self.yaz("ses/a.txt", "a\n")
        self.yaz("serbest.txt", "kimsenin\n")
        self.yaz(".env", "ANAHTAR=1\n")
        self.yaz("ses/ev.txt", f"C:\\Users\\{gizlilik._ev_adi()}\\belgeler\n")
        once = self.g("status", "--porcelain", "-uall")
        o = gonder.oner(self.ayar, self.harita())
        self.assertEqual(self.g("status", "--porcelain", "-uall"), once, "salt okuma: depo değişmez")
        kodlar = {g.kod: g for g in o.gruplar}
        g = kodlar["BE-SES-3"] if "BE-SES-3" in kodlar else next(iter(kodlar.values()))
        self.assertIn("çekirdek/ses.py", g.yollar)
        self.assertIn("ses/a.txt", g.yollar)
        self.assertTrue(g.mesaj.startswith(f"yh: {g.kod} "), g.mesaj)
        self.assertIn("Co-Authored-By", g.mesaj)
        self.assertEqual(o.sahipsiz, ["serbest.txt"])
        gizli = dict(o.gizli)
        self.assertIn(".env", gizli)
        self.assertIn("ses/ev.txt", gizli)
        tum = [y for gg in o.gruplar for y in gg.yollar] + o.sahipsiz
        self.assertNotIn(".env", tum)
        self.assertNotIn("ses/ev.txt", tum)

    def test_izlenen_dosyada_yalniz_eklenen_satir_taranir(self) -> None:
        """MOT-HRT-43: HEAD'de zaten duran kişisel satır yeni değişikliği engellemez; yeni eklenen kişisel satır engeller."""
        ev = f"C:\\Users\\{gizlilik._ev_adi()}\\belgeler"
        self.yaz("belge.md", f"bir\n{ev}\niki\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "eski")
        self.yaz("belge.md", f"bir\n{ev}\niki\nyeni temiz satır\n")
        self.assertEqual(gonder.eklenen_satirlar(self.kok, "belge.md"), [(4, "yeni temiz satır")])
        o = gonder.oner(self.ayar, self.harita())
        self.assertEqual(o.gizli, [])
        self.assertIn("belge.md", o.sahipsiz)
        self.yaz("belge.md", f"bir\n{ev}\niki\nyeni temiz satır\nyine {ev}\n")
        o = gonder.oner(self.ayar, self.harita())
        self.assertEqual([y for y, _ in o.gizli], ["belge.md"])
        self.assertIn("(satır 5)", o.gizli[0][1])
        self.yaz("yeni.md", f"{ev}\n")  # izlenmeyen dosya baştan sona taranır
        self.assertIsNone(gonder.eklenen_satirlar(self.kok, "yeni.md"))
        self.assertIn("yeni.md", dict(gonder.oner(self.ayar, self.harita()).gizli))

    def test_kasa_ayri_grup(self) -> None:
        self.yaz("yol-haritasi/yeni not.md", "n\n")
        o = gonder.oner(self.ayar, self.harita())
        self.assertIsNotNone(o.kasa)
        assert o.kasa is not None
        self.assertEqual(o.kasa.yollar, ["yol-haritasi/yeni not.md"])
        self.assertEqual(o.sahipsiz, [])

    def test_degisiklik_yok(self) -> None:
        o = gonder.oner(self.ayar, self.harita(), [])
        self.assertTrue(o.bos)
        self.assertIn("yok", gonder.metin(o))

    def test_komut_cikti(self) -> None:
        self.yaz("serbest.txt", "x\n")
        self.yaz(".env", "S=1\n")
        ara = io.StringIO()
        with contextlib.redirect_stdout(ara):
            rc = main(["--kok", str(self.kok), "commit"])
        self.assertEqual(rc, 0)
        s = ara.getvalue()
        self.assertIn("SAHİPSİZ", s)
        self.assertIn("ENGELLENDİ", s)
        self.assertIn(".env", s)
        self.assertEqual(self.g("log", "--oneline").count("\n"), 0, "commit atılmadı")


class UygulaTesti(GonderTesti):
    """MOT-HRT-33b: kişinin onayıyla madde başına commit; sahipsiz yalnız kişi derse; gizli hiç girmez."""

    def _komut(self, *a: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["--kok", str(self.kok), "commit", *a])
        return rc, out.getvalue(), err.getvalue()

    def _dosyalar(self, ref: str) -> list[str]:
        return sorted(self.g("-c", "core.quotepath=off", "show", "--no-renames", "--name-only", "--format=", ref).splitlines())

    def test_madde_basina_commit_sahipsiz_ve_gizli_kalir(self) -> None:
        self.bagla("ses/")
        self.yaz("çekirdek/ses.py", "x = 1\n")
        self.yaz("ses/a [1].txt", "a\n")  # köşeli ayraç desen sayılmaz
        self.yaz("serbest.txt", "kimsenin\n")
        self.yaz(".env", "ANAHTAR=1\n")
        self.yaz("yol-haritasi/yeni not.md", "n\n")
        once = int(self.g("rev-list", "--count", "HEAD"))
        rc, s, _ = self._komut("uygula")
        self.assertEqual(rc, 0, s)
        log = self.g("log", "--format=%s", f"-{int(self.g('rev-list', '--count', 'HEAD')) - once}").splitlines()
        madde = [x for x in log if x.startswith("yh: BE-SES-3 ")]
        self.assertEqual(len(madde), 1, log)
        self.assertIn("yh: harita notları", log)
        self.assertEqual(len(log), 2, "sahipsiz commit yok")
        sha = self.g("log", "--format=%H", "--grep=^yh: BE-SES-3 ", "-n", "1")
        self.assertEqual(self._dosyalar(sha), ["ses/a [1].txt", "çekirdek/ses.py"])
        self.assertIn("Co-Authored-By", self.g("log", "-1", "--format=%B", sha))
        kalan = self.g("status", "--porcelain", "-uall")
        self.assertIn("serbest.txt", kalan)
        self.assertIn(".env", kalan)
        self.assertNotIn("ses.py", kalan)
        self.assertIn("Sahipsiz 1 dosya", s)
        self.assertIn("--sahipsiz", s)
        self.assertIn("Push yapılmadı", s)

    def test_sahipsiz_yalniz_kisi_derse(self) -> None:
        self.yaz("serbest.txt", "a\n")
        self.yaz("baska.txt", "b\n")
        self.yaz(".env", "S=1\n")
        rc, s, _ = self._komut("uygula", "--sahipsiz", "serbest.txt")
        self.assertEqual(rc, 0, s)
        self.assertEqual(self.g("log", "-1", "--format=%s"), "yh: sahipsiz dosyalar (kişi onayıyla)")
        self.assertEqual(self._dosyalar("HEAD"), ["serbest.txt"])
        rc, s, _ = self._komut("uygula", "--sahipsiz")
        self.assertEqual(rc, 0, s)
        self.assertEqual(self._dosyalar("HEAD"), ["baska.txt"])
        self.assertIn(".env", self.g("status", "--porcelain", "-uall"), "gizli dosya --sahipsiz ile de girmez")

    def test_sahipsiz_disi_yol_reddedilir_hicbir_sey_yazilmaz(self) -> None:
        self.yaz("serbest.txt", "a\n")
        self.yaz(".env", "S=1\n")
        bas = self.g("rev-parse", "HEAD")
        for yol in (".env", "cekirdek/ilk.txt", "yok.txt"):
            rc, _, e = self._komut("uygula", "--sahipsiz", yol)
            self.assertEqual(rc, 2)
            self.assertIn("sahipsiz listesinde yok", e)
        self.assertEqual(self.g("rev-parse", "HEAD"), bas)
        self.assertEqual(self.g("diff", "--cached", "--name-only"), "", "indeks değişmedi")

    def test_baska_indeks_girdisine_dokunmaz_ad_degisimi_tam(self) -> None:
        self.bagla("ses/")
        self.yaz("ses/eski.txt", "e\n")
        self.yaz("serbest.txt", "s\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "hazırlık")
        self.g("mv", "ses/eski.txt", "ses/yeni.txt")
        self.yaz("serbest.txt", "s2\n")
        self.g("add", "serbest.txt")  # kişinin kendi indeks girdisi: commit'e girmemeli
        rc, s, _ = self._komut("uygula")
        self.assertEqual(rc, 0, s)
        self.assertEqual(self._dosyalar("HEAD"), ["ses/eski.txt", "ses/yeni.txt"], "ad değişimi tek commit")
        self.assertEqual(self.g("diff", "--cached", "--name-only"), "serbest.txt", "kişinin indeksi yerinde")

    def test_kapali_nedende_yazmaz(self) -> None:
        self.bagla("ses/")
        self.yaz("ses/a.txt", "a\n")
        bas = self.g("rev-parse", "HEAD")
        with mock.patch("yolharitasi.kos.baska_zincir", return_value="gece sürücüsü"):
            rc, _, e = self._komut("uygula")
        self.assertEqual(rc, 2)
        self.assertIn("koşu sürüyor", e)
        self.assertEqual(self.g("rev-parse", "HEAD"), bas)

    def test_bos_ve_oneride_sahipsiz_bayragi_yok(self) -> None:
        rc, s, _ = self._komut("uygula")
        self.assertEqual(rc, 0)
        self.assertIn("yok", s)
        rc, _, e = self._komut("oneri", "--sahipsiz")
        self.assertEqual(rc, 2)

    def test_git_hatasi_raporlanir_digerleri_surer(self) -> None:
        self.bagla("ses/")
        self.yaz("ses/a.txt", "a\n")
        self.yaz("yol-haritasi/yeni not.md", "n\n")
        gercek = gonder._commit

        def sahte(ayar, yollar, mesaj, eski):  # type: ignore[no-untyped-def]
            return ("", "kanca reddetti") if mesaj.startswith("yh: BE-SES-3") else gercek(ayar, yollar, mesaj, eski)

        with mock.patch("yolharitasi.gonder._commit", side_effect=sahte):
            rc, _, e = self._komut("uygula")
        self.assertEqual(rc, 2)
        self.assertIn("YAPILAMADI", e)
        self.assertIn("kanca reddetti", e)
        self.assertEqual(self.g("log", "-1", "--format=%s"), "yh: harita notları")
