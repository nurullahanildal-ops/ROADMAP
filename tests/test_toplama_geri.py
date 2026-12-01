"""MOT-BAS-32c: toplamayı geri al: arşiv etiketinden eski hâle dönüş; dal aracının geri alması varsa o."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, toplama_geri, toplama_guvence
from yolharitasi.hata import YhHata

TARIH = "2026-11-19T12:00:00+00:00"


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GeriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        tarih = mock.patch.dict(os.environ, {"GIT_AUTHOR_DATE": TARIH, "GIT_COMMITTER_DATE": TARIH})
        tarih.start()
        self.addCleanup(tarih.stop)
        self.g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
            self.g("config", k, v)
        (self.kok / ".gitignore").write_text("_durum/\n", encoding="utf-8")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")
        self.g("checkout", "-q", "-b", "birlesmis")
        self.commit("m.txt", "m\n", "birleşecek")
        self.g("checkout", "-q", "main")
        self.g("merge", "-q", "--no-ff", "-m", "birleştir", "birlesmis")
        self.g("checkout", "-q", "-b", "benzersiz")
        self.commit("u.txt", "u\n", "benzersiz iş")
        self.g("checkout", "-q", "main")
        (self.kok / "raf2.txt").write_text("raf2\n", encoding="utf-8")
        self.g("stash", "push", "-q", "--include-untracked", "-m", "eski raf")
        (self.kok / "raf.txt").write_text("raf\n", encoding="utf-8")
        self.g("stash", "push", "-q", "--include-untracked", "-m", "raf")
        (self.kok / "m.txt").write_text("m hazır\n", encoding="utf-8")
        self.g("add", "m.txt")
        (self.kok / "m.txt").write_text("m değişti\n", encoding="utf-8")
        (self.kok / "yarim.txt").write_text("commit'siz\n", encoding="utf-8")
        self.once = self.resim()
        self.guv = toplama_guvence.guvence(self.ayar)

    def g(self, *a: str, cwd: Path | None = None) -> str:
        r = subprocess.run(["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def commit(self, yol: str, icerik: str, mesaj: str) -> str:
        (self.kok / yol).write_text(icerik, encoding="utf-8", newline="\n")
        self.g("add", "--", yol)
        self.g("commit", "-q", "-m", mesaj)
        return self.g("rev-parse", "HEAD")

    def resim(self) -> dict[str, str]:
        """Deponun kişiye görünen hâli: dallar, stash listesi, HEAD, index, çalışma ağacı."""
        return {
            "dallar": self.g("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"),
            "stash": self.g("stash", "list", "--format=%H %gs"),
            "head": self.g("symbolic-ref", "HEAD") + " " + self.g("rev-parse", "HEAD"),
            "durum": self.g("status", "--porcelain", "-uall"),
            "index": self.g("ls-files", "-s"),
            "m": (self.kok / "m.txt").read_text(encoding="utf-8"),
            "yarim": (self.kok / "yarim.txt").read_text(encoding="utf-8"),
        }

    def topla(self) -> None:
        """Uygulamanın yıkıcı yüzü: dal ana dala katılır, dallar ve raf silinir, commit'siz iş commit'lenir, budanır."""
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "commit'siz iş")
        self.g("merge", "-q", "--no-ff", "-m", "topla", "benzersiz")
        self.g("branch", "-D", "birlesmis", "benzersiz")
        self.g("branch", "yeni-dal")  # güvenceden sonra açılan dal: geri silmez
        self.g("stash", "clear")
        self.g("reflog", "expire", "--expire=now", "--all")
        self.g("gc", "-q", "--prune=now")

    def cli(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(io.StringIO()):
            rc = cli.main(["--kok", str(self.kok), "toplama-geri", *argv])
        return rc, cikti.getvalue()

    def test_toplamadan_sonra_tek_komutla_eski_hale_doner(self) -> None:
        self.topla()
        self.assertNotEqual(self.resim()["dallar"], self.once["dallar"])
        rc, out = self.cli()
        self.assertEqual(rc, 0, out)
        self.assertIn("Geri alındı", out)
        simdi = self.resim()
        dallar = [s for s in simdi["dallar"].splitlines() if not s.startswith("refs/heads/yeni-dal ")]
        self.assertEqual("\n".join(dallar), self.once["dallar"])
        self.assertIn("refs/heads/yeni-dal ", simdi["dallar"])
        for k in ("stash", "head", "durum", "index", "m", "yarim"):
            self.assertEqual(simdi[k], self.once[k], k)
        kayit = json.loads(toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual((kayit["geri"]["atlandi"], kayit["son"]["damga"]), (0, self.guv["damga"]))
        # ikinci kez: her şey yerinde, hiçbir şey değişmez
        s = toplama_geri.geri(self.ayar)
        self.assertEqual((s["dondu"], s["atlandi"]), (0, 0))
        self.assertEqual(s["yerinde"], len(self.guv["etiketler"]))
        self.assertEqual(self.resim(), simdi)

    def test_dene_hicbir_sey_degistirmez(self) -> None:
        self.topla()
        once = self.resim() | {"kayit": toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8")}
        s = toplama_geri.geri(self.ayar, dene=True)
        self.assertEqual(s["dondu"], 0)
        self.assertGreaterEqual(s["donecek"], 5)
        self.assertEqual(self.resim() | {"kayit": toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8")}, once)
        self.assertIn("yazılmadı", toplama_geri.metin(s))
        s = toplama_geri.geri(replace(self.ayar, salt_okuma=True), dene=True)
        self.assertGreaterEqual(s["donecek"], 5)
        with self.assertRaisesRegex(YhHata, "okuma kipinde"):
            toplama_geri.geri(replace(self.ayar, salt_okuma=True))

    def test_etiket_ve_nesne_yoksa_bundle_dan_getirir(self) -> None:
        e = next(x for x in self.guv["etiketler"] if x["tur"] == "dal" and x["ad"] == "benzersiz")
        self.g("branch", "-D", "benzersiz")
        self.g("update-ref", "-d", e["etiket"])
        self.g("reflog", "expire", "--expire=now", "--all")
        self.g("gc", "-q", "--prune=now")
        r = subprocess.run(["git", "cat-file", "-e", e["sha"]], cwd=self.kok, capture_output=True, check=False)
        self.assertNotEqual(r.returncode, 0, "nesne budanmadı; test anlamsız")
        s = toplama_geri.geri(self.ayar)
        a = next(x for x in s["adimlar"] if x["etiket"] == e["etiket"])
        self.assertEqual((a["durum"], a["nereden"]), ("dondu", "bundle"))
        self.assertEqual(self.g("rev-parse", "refs/heads/benzersiz"), e["sha"])

    def test_commitsiz_is_ezilmez_atlanir_cikis_1(self) -> None:
        self.topla()
        (self.kok / "baska.txt").write_text("sonradan\n", encoding="utf-8")
        rc, out = self.cli()
        self.assertEqual(rc, 1)
        self.assertIn("ATLANDI", out)
        self.assertIn("ezilmez", out)
        self.assertEqual((self.kok / "baska.txt").read_text(encoding="utf-8"), "sonradan\n")
        self.assertEqual(self.g("stash", "list", "--format=%H %gs"), self.once["stash"])  # ötekiler yine döndü
        self.assertFalse((self.kok / "yarim.txt").exists())

    def test_yalniz_duz_git_dal_araci_yok(self) -> None:
        """K-0211: git-town bırakıldı; geri alma ayrı dal aracı çağırmaz, `--dal-araci` seçeneği yok."""
        cagri: list[tuple[str, ...]] = []
        asil = toplama_geri._g

        def izle(kok: Path, *argv: str, **kw: object) -> tuple[int, str, str]:
            cagri.append(argv)
            return asil(kok, *argv, **kw)  # type: ignore[arg-type]

        self.topla()
        with mock.patch.object(toplama_geri, "_g", izle):
            s = toplama_geri.geri(self.ayar)
        self.assertEqual(s["atlandi"], 0)
        self.assertNotIn("dal_araci", s)
        self.assertFalse([a for a in cagri if a and a[0] == "town"], "git town çağrılmaz")
        with self.assertRaises(SystemExit) as hata, redirect_stderr(io.StringIO()):
            self.cli("--dal-araci")
        self.assertEqual(hata.exception.code, 2, "eski seçenek kaldırıldı")

    def test_guvencesiz_durur(self) -> None:
        toplama_guvence.kayit_yolu(self.ayar).unlink()
        with self.assertRaisesRegex(YhHata, "güvence alınmamış"):
            toplama_geri.geri(self.ayar)


if __name__ == "__main__":
    unittest.main()
