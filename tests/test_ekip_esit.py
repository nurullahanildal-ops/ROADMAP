"""Kişi isteği 2026-12-06: ekip kipinde iki makine `ekip dinle` turunda kendiliğinden eşitlenir (`ekip_esit`).
Koşu yokken: geride kalan ana dal ileri sarılır, üye birleşmiş iş dalından ana dala döner, ana makine sakinleşmiş harita
notlarını commit'leyip iter. Kod değişikliği olan ağaca, koşu sürerken, ayar kapalıyken dokunulmaz."""

from __future__ import annotations

import os
import time
from pathlib import Path
from unittest import mock

from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import ekip_esit, ekip_kos, ekip_uzak


class EkipEsitTesti(EkipKurulum):
    def ac(self, kok: Path) -> None:
        t = kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[ekip]\noto_esitle = true\n", encoding="utf-8")
        git(kok, "commit", "--quiet", "-am", "oto eşitle açık")

    def ana_ilerlet(self, ad: str = "yeni.txt") -> str:
        (self.kok / ad).write_text("x\n", encoding="utf-8")
        git(self.kok, "add", ad)
        git(self.kok, "commit", "--quiet", "-m", f"ana: {ad}")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        return git(self.kok, "rev-parse", "HEAD")

    def not_yolu(self) -> Path:
        return next(p for p in sorted(self.ayar.harita.rglob("*.md")) if git(self.kok, "ls-files", str(p)))

    def test_kapaliyken_dokunmaz(self) -> None:
        self.ana_ilerlet()
        self.assertEqual(ekip_esit.tur(self.lap, kosu=False), [])
        self.assertNotEqual(git(self.laptop, "rev-parse", "HEAD"), git(self.laptop, "rev-parse", "origin/main"))

    def test_uye_geride_kalan_ana_dali_ileri_sarar(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        uc = self.ana_ilerlet()
        satir = ekip_esit.tur(self.lap, kosu=False)
        self.assertTrue(any("ileri sarıldı" in s for s in satir), satir)
        self.assertEqual(git(self.laptop, "rev-parse", "HEAD"), uc)

    def test_uye_kirli_uretilen_gorunum_ileri_sarmayi_engellemez(self) -> None:
        """2026-12-08: laptopta SIMDI.md yerelde yeniden üretilmiş (kirli), ana da değiştirmiş: --ff-only reddediyordu."""
        self.ac(self.kok)
        on = self.ayar.harita.relative_to(self.kok).as_posix()
        (self.ayar.harita / "SIMDI.md").write_text("ilk\n", encoding="utf-8")
        git(self.kok, "add", f"{on}/SIMDI.md")
        git(self.kok, "commit", "--quiet", "-m", "görünüm")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        (self.ayar.harita / "SIMDI.md").write_text("ana yeni\n", encoding="utf-8")
        git(self.kok, "commit", "--quiet", "-am", "ana görünüm")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        (self.laptop / on / "SIMDI.md").write_text("laptop yerel üretim\n", encoding="utf-8")
        satir = ekip_esit.tur(self.lap, kosu=False)
        self.assertTrue(any("ileri sarıldı" in s for s in satir), satir)
        self.assertEqual((self.laptop / on / "SIMDI.md").read_text(encoding="utf-8"), "ana yeni\n")

    def test_kosu_surerken_dokunmaz(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        self.ana_ilerlet()
        self.assertEqual(ekip_esit.tur(self.lap, kosu=True), [])

    def test_kod_degisikligi_varken_dokunmaz(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        self.ana_ilerlet()
        (self.laptop / "yarim.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(ekip_esit.tur(self.lap, kosu=False), [])
        self.assertTrue((self.laptop / "yarim.py").is_file())

    def test_uye_birlesmis_dalindan_ana_dala_doner(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        git(self.laptop, "checkout", "--quiet", "-b", "yh/laptop/x")
        (self.laptop / "is.txt").write_text("is\n", encoding="utf-8")
        git(self.laptop, "add", "is.txt")
        git(self.laptop, "commit", "--quiet", "-m", "iş")
        git(self.laptop, "push", "--quiet", "origin", "yh/laptop/x")
        # birleşmemişken dala dokunulmaz
        self.assertEqual(ekip_esit.tur(self.lap, kosu=False), [])
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), "yh/laptop/x")
        git(self.kok, "fetch", "--quiet", "origin")
        git(self.kok, "merge", "--quiet", "--no-ff", "-m", "al", "origin/yh/laptop/x")
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "fetch", "--quiet", "origin")
        satir = ekip_esit.tur(self.lap, kosu=False)
        self.assertTrue(any("main dalına geçildi" in s for s in satir), satir)
        self.assertEqual(git(self.laptop, "rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual(git(self.laptop, "rev-parse", "HEAD"), git(self.kok, "rev-parse", "HEAD"))

    def test_ana_sakin_notu_commitleyip_iter(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        yol = self.not_yolu()
        yol.write_text(yol.read_text(encoding="utf-8") + "\nkişinin notu\n", encoding="utf-8")
        simdi = time.time()
        os.utime(yol, (simdi, simdi))
        with mock.patch.object(ekip_kos, "oto_al", return_value=[]) as oto:
            self.assertEqual(ekip_esit.tur(self.ayar, kosu=False, saat=lambda: simdi + 60), [])  # yazılırken beklenir
            satir = ekip_esit.tur(self.ayar, kosu=False, saat=lambda: simdi + ekip_esit.SAKIN_SN + 1)
        self.assertTrue(oto.called)
        self.assertTrue(any("commit'lendi" in s for s in satir), satir)
        self.assertIn("eşitleme: main itildi", satir)
        self.assertEqual(git(self.kok, "status", "--porcelain"), "")
        self.assertEqual(git(self.kok, "rev-parse", "HEAD"), git(self.kok, "rev-parse", "origin/main"))

    def test_ana_itilmemis_commiti_iter(self) -> None:
        self.ac(self.kok)  # commit var, itilmedi
        satir = ekip_esit.tur(self.ayar, kosu=False)
        self.assertIn("eşitleme: main itildi", satir)
        self.assertEqual(git(self.uzak, "rev-parse", "main"), git(self.kok, "rev-parse", "HEAD"))

    def test_dinle_turu_esitler(self) -> None:
        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        git(self.laptop, "pull", "--quiet", "--ff-only")
        uc = self.ana_ilerlet()
        satir = ekip_uzak.dinle(
            self.lap, baslat=lambda a, k: "", canli=lambda p: False,
            esitle=lambda a: " · ".join(ekip_esit.tur(a, kosu=False)),
        )
        self.assertIn("ileri sarıldı", satir)
        self.assertEqual(git(self.laptop, "rev-parse", "HEAD"), uc)

    def test_dinle_esitlemeyi_ayri_surecte_baslatir(self) -> None:
        self.ac(self.kok)
        with mock.patch.object(ekip_esit, "arka_baslat", return_value="") as arka:
            ekip_uzak.dinle(self.ayar, baslat=lambda a, k: "", canli=lambda p: False)
            self.assertEqual(arka.call_count, 1)
            with mock.patch.object(ekip_uzak, "_kosu", return_value=(True, "gece")):
                ekip_uzak.dinle(self.ayar, baslat=lambda a, k: "", canli=lambda p: True)
            self.assertEqual(arka.call_count, 1)  # koşu sürerken başlatılmaz

    def test_arka_baslat_esitle_komutunu_acar(self) -> None:
        with mock.patch("yolharitasi.ekip_esit.subprocess.Popen") as popen:
            self.assertEqual(ekip_esit.arka_baslat(self.ayar), "")
        komut = popen.call_args.args[0]
        self.assertEqual(komut[-2:], ["ekip", "esitle"])

    def test_cli_esitle(self) -> None:
        import io
        from contextlib import redirect_stdout

        from yolharitasi import cli

        self.ac(self.kok)
        git(self.kok, "push", "--quiet", "origin", "main")
        cikti = io.StringIO()
        with redirect_stdout(cikti), mock.patch.object(ekip_kos, "oto_al", return_value=[]):
            self.assertEqual(cli.main(["--kok", str(self.kok), "ekip", "esitle"]), 0)
        self.assertIn("eşitleme: yapılacak iş yok", cikti.getvalue())
