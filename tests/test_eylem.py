"""P29: eylem kaydı ve `yh geri-al`. Tersi olan eylem (git revert) geri alınır; tersi olmayan varsa hiçbir şey
değişmez; birleştirmeye yalnız `git revert -m 1` önerilir; force push hiçbir yoldan kaydedilmez ve koşmaz."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, eylem
from yolharitasi.hata import YhHata


def git(kok: Path, *a: str) -> str:
    return subprocess.run(["git", *a], cwd=kok, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True).stdout.strip()


class _Kayit:
    """Koşulan komutları kaydeden sahte git."""

    def __init__(self, rc: int = 0) -> None:
        self.komutlar: list[list[str]] = []
        self.rc = rc

    def __call__(self, argv: list[str], cwd: Path) -> tuple[int, str]:
        self.komutlar.append(argv)
        return (self.rc if argv[:3] != ["git", "revert", "--abort"] else 0), "sahte"


class YasakTesti(KasaTesti):
    def test_force_push_ve_gecmis_degistiren_reddedilir(self) -> None:
        for argv in (["git", "push", "--force"], ["git", "push", "-f", "origin", "main"],
                     ["git", "push", "--force-with-lease"], ["git", "push", "origin", "+main"],
                     ["git", "push", "--mirror"], ["git", "push", "origin", "--delete", "dal"], ["git", "push"],
                     ["git", "reset", "--hard", "HEAD~1"], ["git", "branch", "-D", "x"], ["git", "clean", "-fd"],
                     ["git", "rebase", "-i", "HEAD~2"], ["git", "-C", ".", "push", "--force"], ["rm", "-rf", "."],
                     ["git", "revert", "--force"], ["yh", "push"], ["git", "commit", "-m", "x"], []):
            with self.subTest(argv=argv):
                self.assertIsNotNone(eylem.yasak_nedeni(argv))
                with self.assertRaisesRegex(YhHata, "reddedildi"):
                    eylem.kaydet(self.ayar, "commit", {}, [argv])
        self.assertEqual(eylem.oku(self.ayar), [])

    def test_izinli(self) -> None:
        self.assertIsNone(eylem.yasak_nedeni(["git", "revert", "--no-edit", "abc123"]))
        self.assertIsNone(eylem.yasak_nedeni(["yh", "ac", "MOT-KOS-1"]))

    def test_dosyaya_elle_yazilmis_force_push_kosmaz(self) -> None:
        """Kayıt dosyası elle bozulsa da geri-al yasak komutu koşmaz, hiçbir şey değişmez."""
        self.ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
        eylem.dosya(self.ayar).write_text(json.dumps(
            {"kimlik": "E-0001", "zaman": "2026-12-13T10:00:00", "tur": "commit", "ayrinti": {},
             "ters": [["git", "revert", "--no-edit", "abc"], ["git", "push", "--force", "origin", "main"]]}) + "\n",
            encoding="utf-8")
        sahte = _Kayit()
        kod, metin = eylem.geri_al(self.ayar, git=sahte)
        self.assertEqual(kod, 1)
        self.assertIn("hiçbir şey değişmedi", metin)
        self.assertEqual(sahte.komutlar, [])


class KayitTesti(KasaTesti):
    def test_kimlik_sirali_tersiz_alan_yazilmaz(self) -> None:
        a = eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", "aaa"]])
        b = eylem.kaydet(self.ayar, "not", {"ozet": "x"})
        self.assertEqual((a["kimlik"], b["kimlik"]), ("E-0001", "E-0002"))
        self.assertNotIn("ters", b)
        satirlar = eylem.dosya(self.ayar).read_bytes().split(b"\n")
        self.assertEqual(len([s for s in satirlar if s]), 2)
        self.assertNotIn(b"\r", eylem.dosya(self.ayar).read_bytes())
        self.assertNotIn("ters", json.loads(satirlar[1]))

    def test_birlestirmenin_tersi_kaydedilmez(self) -> None:
        with self.assertRaisesRegex(YhHata, "birleştirmenin tersi"):
            eylem.kaydet(self.ayar, eylem.BIRLESTIRME, {}, [["git", "revert", "-m", "1", "abc"]])

    def test_bozuk_satir_atlanir(self) -> None:
        eylem.kaydet(self.ayar, "not", {})
        with eylem.dosya(self.ayar).open("a", encoding="utf-8") as f:
            f.write("{bozuk\n")
        self.assertEqual([k["kimlik"] for k in eylem.oku(self.ayar)], ["E-0001"])


class GeriAlTesti(KasaTesti):
    def test_tersi_olmayan_varsa_hicbir_sey_degismez(self) -> None:
        eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", "aaa"]])
        eylem.kaydet(self.ayar, "dosya_tasi", {"ozet": "taşındı"})
        sahte = _Kayit()
        kod, metin = eylem.geri_al(self.ayar, son=2, git=sahte)
        self.assertEqual(kod, 1)
        self.assertIn("E-0002 dosya_tasi (taşındı): tersi yok", metin)
        self.assertEqual(sahte.komutlar, [])  # E-0001'in tersi de koşmadı
        self.assertEqual(len(eylem.oku(self.ayar)), 2)  # geri_al kaydı yok

    def test_birlestirme_yalniz_oneri(self) -> None:
        eylem.kaydet(self.ayar, eylem.BIRLESTIRME, {"dal": "yh/x", "sha": "f00d", "oneri": "git revert -m 1 f00d"})
        sahte = _Kayit()
        kod, metin = eylem.geri_al(self.ayar, git=sahte)
        self.assertEqual(kod, 1)
        self.assertIn("öneri (elle): git revert -m 1 f00d", metin)
        self.assertEqual(sahte.komutlar, [])

    def test_sira_yeniden_eskiye_ve_bir_kez(self) -> None:
        eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", "aaa"]])
        eylem.kaydet(self.ayar, "commit", {"madde": "A-2"}, [["git", "revert", "--no-edit", "bbb"]])
        sahte = _Kayit()
        kod, metin = eylem.geri_al(self.ayar, son=2, git=sahte)
        self.assertEqual(kod, 0, metin)
        self.assertEqual([a[-1] for a in sahte.komutlar], ["bbb", "aaa"])
        self.assertEqual(eylem.geri_al(self.ayar, git=sahte), (0, "geri-al: geri alınacak eylem yok"))
        with self.assertRaisesRegex(YhHata, "zaten geri alındı"):
            eylem.secilenler(self.ayar, kimlik="E-0001")

    def test_kimlik_ile(self) -> None:
        eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", "aaa"]])
        eylem.kaydet(self.ayar, "not", {})
        sahte = _Kayit()
        self.assertEqual(eylem.geri_al(self.ayar, kimlik="E-0001", git=sahte)[0], 0)
        self.assertEqual(sahte.komutlar, [["git", "revert", "--no-edit", "aaa"]])
        with self.assertRaisesRegex(YhHata, "bulunamadı"):
            eylem.geri_al(self.ayar, kimlik="E-0099", git=sahte)

    def test_revert_duserse_abort_ve_kayit_yok(self) -> None:
        eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", "aaa"]])
        sahte = _Kayit(rc=1)
        kod, metin = eylem.geri_al(self.ayar, git=sahte)
        self.assertEqual(kod, 1)
        self.assertIn("geri alınamadı", metin)
        self.assertEqual(sahte.komutlar[-1], ["git", "revert", "--abort"])
        self.assertEqual([k["tur"] for k in eylem.oku(self.ayar)], ["commit"])

    def test_gercek_git_revert(self) -> None:
        kok = self.ayar.kod_kok
        (kok / "a.txt").write_text("bir\n", encoding="utf-8")
        for a in (("init", "-q", "-b", "main"), ("config", "user.name", "yh test"),
                  ("config", "user.email", "test@example.com"), ("config", "commit.gpgsign", "false"),
                  ("add", "-A"), ("commit", "-q", "-m", "ilk")):
            git(kok, *a)
        (kok / "a.txt").write_text("iki\n", encoding="utf-8")
        git(kok, "commit", "-q", "-am", "değişiklik")
        sha = git(kok, "rev-parse", "--short", "HEAD")
        eylem.kaydet(self.ayar, "commit", {"madde": "A-1"}, [["git", "revert", "--no-edit", sha]])
        kod, metin = eylem.geri_al(self.ayar)
        self.assertEqual(kod, 0, metin)
        self.assertEqual((kok / "a.txt").read_text(encoding="utf-8"), "bir\n")
        self.assertIn("Revert", git(kok, "log", "-1", "--format=%s"))
        self.assertEqual(git(kok, "rev-list", "--count", "HEAD"), "3")  # geçmiş yeniden yazılmadı

    def test_cli(self) -> None:
        eylem.kaydet(self.ayar, "dosya_tasi", {"ozet": "taşındı"})
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.calistir(["--kok", str(self.kok), "geri-al", "--son", "1"])
        self.assertEqual(kod, 1)
        self.assertIn("hiçbir şey değişmedi", cikti.getvalue())
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            cli.calistir(["--kok", str(self.kok), "geri-al", "--liste"])
        self.assertIn("E-0001 dosya_tasi (taşındı) · ters yok", cikti.getvalue())


class KosKaydiTesti(KasaTesti):
    def test_madde_commit_eylemi(self) -> None:
        from yolharitasi import kos

        m = mock.Mock(kod="A-1", id="a1")
        kos._commit_eylemi(self.ayar, m, ["h1", "c1"])
        k = eylem.oku(self.ayar)[0]
        self.assertEqual((k["tur"], k["ayrinti"]["madde"]), ("commit", "A-1"))
        self.assertEqual(k["ters"], [["git", "revert", "--no-edit", "h1"], ["git", "revert", "--no-edit", "c1"]])
        kos._commit_eylemi(self.ayar, m, [])
        self.assertEqual(len(eylem.oku(self.ayar)), 1)

    def test_birlestirme_eylemi_tersiz(self) -> None:
        from yolharitasi import ekip_kos

        with mock.patch.object(ekip_kos, "_git", return_value=(0, "abc1234\n", "")):
            ekip_kos._birlestirme_eylemi(self.ayar, "yh/laptop", "main")
        k = eylem.oku(self.ayar)[0]
        self.assertEqual(k["tur"], "birlestirme")
        self.assertNotIn("ters", k)
        self.assertEqual(k["ayrinti"]["oneri"], "git revert -m 1 abc1234")
