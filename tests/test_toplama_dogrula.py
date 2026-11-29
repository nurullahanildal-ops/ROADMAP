"""MOT-BAS-32b: toplamadan sonra her eski uç arşiv etiketiyle erişilebilir mi; değilse dur."""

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
from yolharitasi import cli, toplama_dogrula, toplama_guvence
from yolharitasi.hata import YhHata

TARIH = "2026-11-19T12:00:00+00:00"


@unittest.skipIf(shutil.which("git") is None, "git yok")
class DogrulaTesti(KasaTesti):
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
        self.benzersiz = self.commit("u.txt", "u\n", "benzersiz iş")
        self.g("checkout", "-q", "main")
        (self.kok / "raf.txt").write_text("raf\n", encoding="utf-8")
        self.g("stash", "push", "-q", "--include-untracked", "-m", "raf")
        self.raf = self.g("rev-parse", "stash@{0}")
        (self.kok / "yarim.txt").write_text("commit'siz\n", encoding="utf-8")
        self.guv = toplama_guvence.guvence(self.ayar)

    def g(self, *a: str, cwd: Path | None = None) -> str:
        r = subprocess.run(["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def commit(self, yol: str, icerik: str, mesaj: str) -> str:
        (self.kok / yol).write_text(icerik, encoding="utf-8", newline="\n")
        self.g("add", "--", yol)
        self.g("commit", "-q", "-m", mesaj)
        return self.g("rev-parse", "HEAD")

    def topla(self) -> None:
        """Uygulamanın yıkıcı yüzü: dallar, raf, commit'siz iş gider; reflog ve sahipsiz nesneler budanır."""
        self.g("branch", "-D", "birlesmis", "benzersiz")
        self.g("stash", "clear")
        (self.kok / "yarim.txt").unlink()
        self.g("reflog", "expire", "--expire=now", "--all")
        self.g("gc", "-q", "--prune=now")

    def etiket(self, tur: str) -> dict[str, str]:
        return next(e for e in self.guv["etiketler"] if e["tur"] == tur and (tur != "dal" or e["ad"] == "benzersiz"))

    def cli(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with redirect_stdout(cikti), redirect_stderr(io.StringIO()):
            rc = cli.main(["--kok", str(self.kok), "toplama-dogrula", *argv])
        return rc, cikti.getvalue()

    def test_toplamadan_sonra_kayip_sifir(self) -> None:
        self.topla()
        self.assertEqual(self.g("branch", "--format=%(refname:short)"), "main")
        s = toplama_dogrula.durdur(self.ayar)
        self.assertEqual(s["kayip"], 0)
        self.assertEqual(s["tamam"], len(self.guv["etiketler"]))
        self.assertEqual(sorted(u["tur"] for u in s["uclar"]), ["commitsiz", "dal", "dal", "dal", "stash"])
        self.assertEqual(s["bundle"], "tamam")
        self.assertIn("Kayıp yok", toplama_dogrula.metin(s))
        kayit = json.loads(toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual(kayit["dogrulama"]["kayip"], 0)
        self.assertEqual(kayit["son"]["damga"], self.guv["damga"])  # güvence kaydı bozulmadı
        rc, out = self.cli()
        self.assertEqual(rc, 0)
        self.assertIn("Kayıp yok", out)

    def test_etiket_silinip_nesne_budanirsa_durur_bundle_yolu_soyler(self) -> None:
        e = self.etiket("dal")
        self.topla()
        self.g("update-ref", "-d", e["etiket"])
        self.g("gc", "-q", "--prune=now")
        r = subprocess.run(["git", "cat-file", "-e", self.benzersiz], cwd=self.kok, capture_output=True, check=False)
        self.assertNotEqual(r.returncode, 0, "nesne budanmadı; test anlamsız")
        s = toplama_dogrula.dogrula(self.ayar)
        self.assertEqual(s["kayip"], 1)
        u = next(x for x in s["uclar"] if x["durum"] != "tamam")
        self.assertEqual((u["etiket"], u["durum"]), (e["etiket"], "nesne_yok"))
        self.assertEqual(len(u["geri"]), 1)
        self.assertIn("git fetch", u["geri"][0])
        with self.assertRaisesRegex(YhHata, "toplama durdu: 1 eski uç"):
            toplama_dogrula.durdur(self.ayar)
        rc, out = self.cli()
        self.assertEqual(rc, 1)
        self.assertIn("DUR: 1 /", out)
        self.assertIn("commit depoda yok", out)
        # söylenen geri yolu gerçekten getirir; sonra kayıp sıfır
        subprocess.run(u["geri"][0], cwd=self.kok, shell=True, check=True, capture_output=True)
        self.assertEqual(toplama_dogrula.durdur(self.ayar)["kayip"], 0)

    def test_etiket_kayar_ya_da_silinirse_nesne_yerindeyken_de_durur(self) -> None:
        raf = self.etiket("stash")
        dal = self.etiket("dal")
        self.g("update-ref", raf["etiket"], self.g("rev-parse", "main"))
        self.g("update-ref", "-d", dal["etiket"])  # dal hâlâ duruyor: nesne var, etiket yok
        s = toplama_dogrula.dogrula(self.ayar)
        durum = {u["etiket"]: u for u in s["uclar"] if u["durum"] != "tamam"}
        self.assertEqual(durum[raf["etiket"]]["durum"], "etiket_kaymis")
        self.assertEqual(durum[dal["etiket"]]["durum"], "etiket_yok")
        self.assertIn(f"git update-ref {dal['etiket']} {dal['sha']}", durum[dal["etiket"]]["geri"])
        self.assertIn("başka commit", toplama_dogrula.metin(s))
        self.assertEqual(s["kayip"], 2)

    def test_bundle_bozuk_uyarir_etiketler_saglamsa_durmaz(self) -> None:
        Path(self.guv["bundle"]["yol"]).write_bytes(b"bozuk")
        s = toplama_dogrula.durdur(self.ayar)
        self.assertEqual(s["bundle"], "bozuk")
        self.assertIn("bundle bozuk", toplama_dogrula.metin(s))

    def test_guvencesiz_ve_okuma_kipi(self) -> None:
        toplama_guvence.kayit_yolu(self.ayar).unlink()
        with self.assertRaisesRegex(YhHata, "güvence alınmamış"):
            toplama_dogrula.dogrula(self.ayar)
        self.guv = toplama_guvence.guvence(self.ayar)
        once = toplama_guvence.kayit_yolu(self.ayar).read_bytes()
        s = toplama_dogrula.dogrula(replace(self.ayar, salt_okuma=True))
        self.assertEqual(s["kayip"], 0)
        self.assertEqual(toplama_guvence.kayit_yolu(self.ayar).read_bytes(), once)
        rc, out = self.cli("--json")
        self.assertEqual((rc, json.loads(out)["kayip"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
