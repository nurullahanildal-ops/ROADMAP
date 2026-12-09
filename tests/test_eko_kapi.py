"""EKO-KTL-3a / 3b: iki yönlü Git, sahiplik yarışı ve merge; iki makine yerine tek çıplak depo ve iki klon."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi.eko import kapi
from yolharitasi.hata import YhHata


def _git(kok: Path, *argv: str) -> str:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@t"]
    c = subprocess.run(
        ["git", *kimlik, *argv], cwd=kok, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
    )
    return c.stdout.strip()


class IkiKlon(unittest.TestCase):
    def setUp(self) -> None:
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        kok = Path(d.name)
        _git(kok, "init", "--bare", "-b", "main", "ortak.git")
        _git(kok, "clone", "ortak.git", "a")
        self.a, self.b, self.ortak = kok / "a", kok / "b", kok / "ortak.git"
        self._commit(self.a, "ilk")
        _git(kok, "clone", "ortak.git", "b")
        for klon in (self.a, self.b):
            _git(klon, "config", "user.name", "t")
            _git(klon, "config", "user.email", "t@t")

    def _commit(self, klon: Path, metin: str) -> None:
        alan = klon / kapi.GOREV_AGACI
        alan.mkdir(parents=True, exist_ok=True)
        (alan / "A.md").write_text(metin, encoding="utf-8")
        _git(klon, "add", "-A")
        _git(klon, "commit", "-m", metin)
        _git(klon, "push", "origin", "HEAD:main")


class IkiYonluGit(IkiKlon):
    def _denetle(self) -> list[kapi.Kontrol]:
        return kapi.iki_yonlu_git(kapi.yerel_git(self.a), kapi.yerel_git(self.b), iz="deneme")

    def test_esit_klonlar_gecer_ve_iz_birakmaz(self) -> None:
        once = _git(self.ortak, "rev-parse", "main")
        sonuc = self._denetle()
        self.assertEqual([True] * 4, [k.gecti for k in sonuc], sonuc)
        self.assertEqual("", _git(self.ortak, "for-each-ref", "refs/yh"))
        self.assertEqual(once, _git(self.ortak, "rev-parse", "main"))

    def test_geride_kalan_klonda_gorev_agaci_kalir(self) -> None:
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": f"{int(time.time()) - 3600} +0000"}):
            self._commit(self.a, "yeni")
        self.assertEqual([True, True, True, False], [k.gecti for k in self._denetle()])

    def test_taze_commit_gerisindeki_klon_gecer(self) -> None:
        self._commit(self.a, "az önce")
        self.assertEqual([True] * 4, [k.gecti for k in self._denetle()])

    def test_is_dalinda_onde_olan_klon_gecer(self) -> None:
        """Laptop kendi iş dalında commit taşır (gerçek deneme 2026-12-08: yh/laptop/mot-kos-132, 7 önde): ağaç aynı."""
        _git(self.b, "checkout", "-q", "-b", "yh/laptop/x")
        (self.b / kapi.GOREV_AGACI / "A.md").write_text("laptop yarım iş", encoding="utf-8")
        _git(self.b, "commit", "-qam", "yarım")
        self.assertEqual([True] * 4, [k.gecti for k in self._denetle()])

    def test_ortak_depoya_erisemeyen_klon_kalir(self) -> None:
        _git(self.b, "remote", "set-url", "origin", str(self.b / "yok.git"))
        sonuc = self._denetle()
        self.assertEqual([False, False, False], [k.gecti for k in sonuc[:3]], sonuc)
        self.assertEqual("", _git(self.ortak, "for-each-ref", "refs/yh"))


    def _yarisi_denetle(self, laptop: kapi.Git | None = None) -> list[kapi.Kontrol]:
        laptop = laptop or kapi.yerel_git(self.b)
        return kapi.sahiplik_ve_merge(kapi.yerel_git(self.a), laptop, self.a, iz="deneme")

    def _iz_yok(self) -> None:
        for klon in (self.ortak, self.a, self.b):
            self.assertEqual("", _git(klon, "for-each-ref", "refs/yh", "refs/notes"), klon)
        self.assertEqual(1, len(_git(self.a, "worktree", "list").splitlines()))

    def test_yaris_paralel_ve_cakisma_gecer_agaca_dokunmaz(self) -> None:
        (self.a / kapi.GOREV_AGACI / "A.md").write_text("yarım iş", encoding="utf-8")
        once = _git(self.a, "rev-parse", "HEAD"), _git(self.a, "status", "--porcelain")
        sonuc = self._yarisi_denetle()
        self.assertEqual([True] * 3, [k.gecti for k in sonuc], sonuc)
        self.assertEqual(once, (_git(self.a, "rev-parse", "HEAD"), _git(self.a, "status", "--porcelain")))
        self._iz_yok()

    def test_kosulsuz_iten_makine_yarisi_bozar(self) -> None:
        gercek = kapi.yerel_git(self.b)

        def zorlayan(*argv: str) -> tuple[int, str, str]:
            if argv[0] == "push" and argv[1].endswith("/sahip:"):
                # Sıra sabit: masaüstü aldıktan sonra üstüne zorla yazar.
                bitis = time.monotonic() + 30
                while not _git(self.ortak, "for-each-ref", "refs/yh/kapi/deneme/sahip") and time.monotonic() < bitis:
                    time.sleep(0.05)
                argv = ("push", "--force", *argv[2:])
            return gercek(*argv)

        self.assertFalse(self._yarisi_denetle(zorlayan)[0].gecti)
        self._iz_yok()

    def test_ortak_depoya_erisemeyen_makine_kaybetti_sayilmaz(self) -> None:
        _git(self.b, "remote", "set-url", "origin", str(self.b / "yok.git"))
        sonuc = self._yarisi_denetle()
        self.assertEqual([False] * 3, [k.gecti for k in sonuc], sonuc)
        self._iz_yok()

    def test_birlesme_geri_alinmazsa_kalir(self) -> None:
        def birakan(kok: Path, uzak: str, *_: object) -> None:
            subprocess.run(["git", "merge", uzak], cwd=kok, capture_output=True, check=False)
            raise YhHata(f"(çakışma): {_git(self.a, 'rev-parse', 'HEAD')}")

        with mock.patch.object(kapi, "_birlestir", birakan):
            son = self._yarisi_denetle()[2]
        self.assertFalse(son.gecti)
        self.assertRegex(son.ayrinti, r"^birleştirme geri alınmadı: çalışma ağacı: \S")
        self._iz_yok()

    def _birlesirken(self, yan: object) -> kapi.Kontrol:
        gercek = kapi._birlestir

        def araya(kok: Path, *a: object) -> None:
            yan()  # type: ignore[operator]
            gercek(kok, *a)  # type: ignore[arg-type]

        with mock.patch.object(kapi, "_birlestir", araya):
            return self._yarisi_denetle()[2]

    def test_ote_surecin_harita_yazimi_bozulma_sayilmaz(self) -> None:
        """Gerçek koşu 2026-12-09 01:56: bekçi koşu sırasında harita dosyasını yazdı, 8 KALDI oldu (EKO-KTL-8)."""
        son = self._birlesirken(lambda: (self.a / kapi.GOREV_AGACI / "A.md").write_text("bekçi", encoding="utf-8"))
        self.assertTrue(son.gecti, son)
        self._iz_yok()

    def test_araya_giren_commit_ve_itme_gecer(self) -> None:
        """Gerçek koşu 2026-12-09 03:01: gece koşusu sınama sırasında ana dala commit attı (S-0147)."""
        son = self._birlesirken(lambda: self._commit(self.a, "araya giren"))
        self.assertTrue(son.gecti, son)
        self.assertIn("ileri gitti", son.ayrinti)
        self._iz_yok()

    def test_oteki_makinenin_itmesi_gecer(self) -> None:
        son = self._birlesirken(lambda: self._commit(self.b, "laptop itti"))
        self.assertTrue(son.gecti, son)
        self._iz_yok()

    def test_head_geri_sarilirsa_kalir(self) -> None:
        self._commit(self.a, "ikinci")
        eski, yeni = (_git(self.a, "rev-parse", r)[:8] for r in ("HEAD", "HEAD~1"))
        son = self._birlesirken(lambda: _git(self.a, "reset", "--soft", "HEAD~1"))
        self.assertEqual((False, f"HEAD geri sarıldı ya da ayrıştı ({eski} → {yeni})"), (son.gecti, son.ayrinti))
        self._iz_yok()

    def test_origin_main_geri_sarilirsa_kalir(self) -> None:
        self._commit(self.a, "ikinci")
        eski, yeni = (_git(self.ortak, "rev-parse", r)[:8] for r in ("main", "main~1"))
        son = self._birlesirken(lambda: _git(self.ortak, "update-ref", "refs/heads/main", "main~1"))
        beklenen = f"origin/main geri sarıldı ya da ayrıştı ({eski} → {yeni})"
        self.assertEqual((False, beklenen), (son.gecti, son.ayrinti))
        self._iz_yok()

    def test_ana_agacta_birlesme_izi_kalirsa_kalir(self) -> None:
        iz = self.a / ".git" / "MERGE_HEAD"
        son = self._birlesirken(lambda: iz.write_text(_git(self.a, "rev-parse", "HEAD") + "\n", encoding="ascii"))
        self.assertEqual((False, "ana ağaçta birleşme izi kaldı: MERGE_HEAD"), (son.gecti, son.ayrinti))
        self._iz_yok()

    def test_sinama_notu_ana_dala_girerse_kalir(self) -> None:
        def sizdir() -> None:
            ana = _git(self.a, "rev-parse", "HEAD")
            not_ucu = _git(self.a, "rev-parse", "refs/notes/yh-kapi/deneme")
            agac = _git(self.a, "rev-parse", "HEAD:")
            karisik = _git(self.a, "commit-tree", agac, "-p", ana, "-p", not_ucu, "-m", "sızdı")
            _git(self.a, "update-ref", "HEAD", karisik)

        son = self._birlesirken(sizdir)
        self.assertFalse(son.gecti)
        self.assertRegex(son.ayrinti, r"^sınama notu HEAD içine girdi \([0-9a-f]{8} → [0-9a-f]{8}\)$")
        self._iz_yok()


class Rapor(IkiKlon):
    def _ssh_gibi(self, url: str) -> kapi.Git:
        """Laptop: uzak kabuk süzgecinden geçmeyen argüman burada da reddedilir."""
        gercek = kapi.yerel_git(self.b)

        def calistir(*argv: str) -> tuple[int, str, str]:
            kapi.uzak_arguman_dogrula(argv)  # süzgeç yazıldığı gibi argümana: sahte adres çevrilmeden önce
            if argv == ("remote", "get-url", "origin"):
                return 0, url, ""
            return gercek(*("origin" if a == url else a for a in argv))

        return calistir

    def _rapor(self, laptop_url: str) -> list[kapi.Kontrol]:
        gercek = kapi.yerel_git(self.a)

        def masaustu(*argv: str) -> tuple[int, str, str]:
            if argv == ("remote", "get-url", "origin"):
                return 0, "git@gitea:v/depo.git", ""
            # Sahte Gitea adresi push'ta yerel çıplak depoya döner.
            return gercek(*(str(self.ortak) if a.startswith("git@gitea:") else a for a in argv))

        laptop = self._ssh_gibi(laptop_url)
        return kapi.kapi_raporu(masaustu, laptop, self.a, "laptop", iz="deneme")

    def _gorev_birlestir(self) -> None:
        _git(self.a, "checkout", "-b", "yh/laptop/is")
        _git(self.a, "commit", "--allow-empty", "-m", "iş")
        _git(self.a, "checkout", "main")
        _git(self.a, "merge", "--no-ff", "-m", "yh ekip al: yh/laptop/is", "yh/laptop/is")
        _git(self.a, "push", "origin", "main")
        _git(self.b, "pull", "origin", "main")

    def test_sahte_laptop_gercek_suzgec_kadar_siki(self) -> None:
        url = "git@gitea:v/de po.git"
        with self.assertRaises(YhHata):
            self._ssh_gibi(url)("push", url, "HEAD:refs/yh/kapi/x")

    def test_dokuz_madde_gecer(self) -> None:
        self._gorev_birlestir()
        sonuc = self._rapor("git@gitea:v/depo.git")
        self.assertEqual([True] * 9, [k.gecti for k in sonuc], sonuc)
        self.assertIn("Sonuç: GEÇTİ (9/9)", kapi.rapor_metni(sonuc, "laptop", "t"))

    def test_baska_depoya_bagli_laptop_ve_birlesmemis_gorev_kalir(self) -> None:
        sonuc = self._rapor("https://example.invalid/depo.git")
        self.assertEqual([1, 2, 9], [i for i, k in enumerate(sonuc, 1) if not k.gecti], sonuc)
        self.assertIn("Sonuç: KALDI (6/9)", kapi.rapor_metni(sonuc, "laptop", "t"))


class SshGit(unittest.TestCase):
    def test_komut_uzak_klonda_calisir(self) -> None:
        bitti = subprocess.CompletedProcess([], 0, "abc\n", "")
        with mock.patch.object(kapi.subprocess, "run", return_value=bitti) as run:
            sonuc = kapi.ssh_git("laptop", r"C:\Projeler\yol haritasi")("rev-parse", "HEAD:")
        self.assertEqual((0, "abc", ""), sonuc)
        self.assertEqual(r'git -C "C:\Projeler\yol haritasi" rev-parse HEAD:', run.call_args.args[0][-1])

    def test_push_adresi_gonderilir_bastaki_at_gonderilmez(self) -> None:
        """Gerçek deneme 2026-12-08: laptop push'u `git@gitea:…` adresini taşır; süzgeç onu reddediyordu (4 madde kaldı)."""
        with mock.patch.object(kapi.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            kapi.ssh_git("laptop", "C:/k")("push", "git@gitea:varez/yol-haritasi.git", "abc:refs/yh/kapi/x")
        self.assertIn("git@gitea:varez/yol-haritasi.git", run.call_args.args[0][-1])
        with mock.patch.object(kapi.subprocess, "run") as run, self.assertRaises(YhHata):
            kapi.ssh_git("laptop", "C:/k")("@args")  # PowerShell'de baştaki @ yayma işlecidir
        run.assert_not_called()

    def test_kacis_isteyen_arguman_gonderilmez(self) -> None:
        with mock.patch.object(kapi.subprocess, "run") as run, self.assertRaises(YhHata):
            kapi.ssh_git("laptop", "C:/k")("rev-parse", "HEAD&calc")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
