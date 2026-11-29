"""MOT-BAS-32a: yıkıcı adımdan önce her uca arşiv etiketi + bir kez tüm geçmişin bundle yedeği; yıkımdan sonra geri gelir."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, toplama_guvence
from yolharitasi.hata import YhHata

TARIH = "2026-11-19T12:00:00+00:00"


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GuvenceTesti(KasaTesti):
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

    def g(self, *a: str, cwd: Path | None = None) -> str:
        r = subprocess.run(["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def commit(self, yol: str, icerik: str, mesaj: str) -> str:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")
        self.g("add", "--", yol)
        self.g("commit", "-q", "-m", mesaj)
        return self.g("rev-parse", "HEAD")

    def daginik(self) -> dict[str, str]:
        """Benzersiz iki dal, iki stash (biri yalnız reflog'da), ayrık worktree, commit'siz iş (izlenmeyen dahil)."""
        uc: dict[str, str] = {}
        self.g("checkout", "-q", "-b", "ozellik/a")
        uc["a"] = self.commit("a.txt", "a\n", "a")
        self.g("checkout", "-q", "main")
        self.g("checkout", "-q", "-b", "b")
        uc["b"] = self.commit("b.txt", "b\n", "b")
        self.g("checkout", "-q", "main")
        for i in (1, 2):
            (self.kok / f"s{i}.txt").write_text(f"s{i}\n", encoding="utf-8")
            self.g("stash", "push", "-q", "--include-untracked", "-m", f"raf {i}")
        uc["stash1"] = self.g("rev-parse", "stash@{1}")
        uc["stash0"] = self.g("rev-parse", "stash@{0}")
        wt = self._gecici / "ayrik agac"
        self.g("worktree", "add", "-q", "--detach", str(wt), "main")
        uc["ayrik"] = self.commit_wt(wt)
        (self.kok / "ana.txt").write_text("hazır\n", encoding="utf-8")
        self.g("add", "ana.txt")
        (self.kok / "ana.txt").write_text("hazır sonra değişti\n", encoding="utf-8")
        (self.kok / "yeni dosya.txt").write_text("izlenmeyen\n", encoding="utf-8")
        return uc

    def commit_wt(self, wt: Path) -> str:
        (wt / "w.txt").write_text("w\n", encoding="utf-8")
        self.g("add", "w.txt", cwd=wt)
        self.g("commit", "-q", "-m", "ayrık iş", cwd=wt)
        return self.g("rev-parse", "HEAD", cwd=wt)

    def test_her_uc_etiketlenir_bundle_dogrulanir_yikimdan_sonra_geri_gelir(self) -> None:
        uc = self.daginik()
        durum_once = self.g("status", "--porcelain", "-uall")
        stash_once = self.g("stash", "list")
        s = toplama_guvence.guvence(self.ayar)
        self.assertTrue(s["yeni"])
        turler = sorted(e["tur"] for e in s["etiketler"])
        self.assertEqual(turler, ["ayrik", "commitsiz", "dal", "dal", "dal", "stash", "stash"])
        shalar = {e["sha"] for e in s["etiketler"]}
        for k in ("a", "b", "stash0", "stash1", "ayrik"):
            self.assertIn(uc[k], shalar, k)
        # kişinin index'i, çalışma ağacı ve rafı aynı kaldı
        self.assertEqual(self.g("status", "--porcelain", "-uall"), durum_once)
        self.assertEqual(self.g("stash", "list"), stash_once)
        bundle = Path(s["bundle"]["yol"])
        self.assertTrue(bundle.is_file())
        self.assertIn(str(Path(self.g("rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()), str(bundle))
        bas = toplama_guvence.bundle_basliklar(self.kok, bundle)
        assert bas is not None
        self.assertNotIn("HEAD", bas)
        for e in s["etiketler"]:
            self.assertEqual(bas[e["etiket"]], e["sha"])
        kayit = json.loads(toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual(kayit["son"]["damga"], s["damga"])

        # yıkım: dallar, raf, worktree, etiketler, commit'siz iş gider; nesneler budanır
        self.g("worktree", "remove", "--force", str(self._gecici / "ayrik agac"))
        self.g("branch", "-D", "ozellik/a", "b")
        self.g("stash", "clear")
        self.g("reset", "-q", "--hard")
        self.g("clean", "-fdq", "-e", "_durum")
        for e in s["etiketler"]:
            self.g("update-ref", "-d", e["etiket"])
        self.g("reflog", "expire", "--expire=now", "--all")
        self.g("gc", "-q", "--prune=now")
        r = subprocess.run(["git", "cat-file", "-e", uc["a"]], cwd=self.kok, capture_output=True, check=False)
        self.assertNotEqual(r.returncode, 0, "yıkım nesneyi silmedi; test anlamsız")

        # geri getirme: bundle'dan her uç döner
        with tempfile.TemporaryDirectory() as d:
            klon = Path(d) / "klon"
            subprocess.run(["git", "clone", "-q", "--mirror", str(bundle), str(klon)], check=True, capture_output=True)
            for e in s["etiketler"]:
                self.assertEqual(self.g("rev-parse", e["etiket"], cwd=klon), e["sha"])
            anlik = next(e for e in s["etiketler"] if e["tur"] == "commitsiz")
            self.assertEqual(self.g("show", f"{anlik['sha']}:yeni dosya.txt", cwd=klon), "izlenmeyen")
            self.assertEqual(self.g("show", f"{anlik['sha']}:ana.txt", cwd=klon), "hazır sonra değişti")
            self.assertEqual(self.g("show", f"{anlik['sha']}^2:ana.txt", cwd=klon), "hazır")  # index ayrı commit
            self.assertEqual(self.g("show", f"{uc['stash1']}^3:s1.txt", cwd=klon), "s1")  # reflog'daki raf

    def test_ikinci_cagri_yeniden_yapmaz_yeni_uc_yeni_guvence(self) -> None:
        self.daginik()
        ilk = toplama_guvence.guvence(self.ayar)
        ikinci = toplama_guvence.guvence(self.ayar)
        self.assertFalse(ikinci["yeni"])
        self.assertEqual(ikinci["damga"], ilk["damga"])
        self.assertEqual(len(list(Path(ilk["bundle"]["yol"]).parent.glob("*.bundle"))), 1)
        self.assertEqual(toplama_guvence.sart(self.ayar)["damga"], ilk["damga"])
        self.g("branch", "yeni-dal", "ozellik/a~0")
        self.g("checkout", "-q", "b")
        self.g("checkout", "-q", "main")
        self.assertEqual(toplama_guvence.gecerli(self.ayar), "")  # aynı sha: kapsanıyor
        self.g("checkout", "-q", "-b", "c")
        self.commit("c.txt", "c\n", "c")
        self.assertIn("yeni uç", toplama_guvence.gecerli(self.ayar))
        with self.assertRaises(YhHata):
            toplama_guvence.sart(self.ayar)
        ucuncu = toplama_guvence.guvence(self.ayar)
        self.assertTrue(ucuncu["yeni"])
        self.assertNotEqual(ucuncu["damga"], ilk["damga"])
        self.assertEqual(len(json.loads(toplama_guvence.kayit_yolu(self.ayar).read_text(encoding="utf-8"))["gecmis"]), 2)

    def test_bundle_bozulursa_ya_da_etiket_silinirse_gecersiz(self) -> None:
        s = toplama_guvence.guvence(self.ayar)
        self.g("update-ref", "-d", s["etiketler"][0]["etiket"])
        self.assertIn("etiketi yok", toplama_guvence.gecerli(self.ayar))
        s = toplama_guvence.guvence(self.ayar)
        Path(s["bundle"]["yol"]).write_bytes(b"bozuk")
        self.assertIn("sha256", toplama_guvence.gecerli(self.ayar))

    def test_sart_guvencesiz_durur(self) -> None:
        with self.assertRaisesRegex(YhHata, "güvence alınmamış"):
            toplama_guvence.sart(self.ayar)

    def test_dene_ve_okuma_kipi_yazmaz(self) -> None:
        self.daginik()
        etiket_once = self.g("for-each-ref", "refs/tags")
        d = toplama_guvence.guvence(self.ayar, dene=True)
        self.assertTrue(d["dene"])
        self.assertIn("Etiketlenecek", toplama_guvence.metin(d))
        with self.assertRaises(YhHata):
            toplama_guvence.guvence(replace(self.ayar, salt_okuma=True))
        self.assertEqual(self.g("for-each-ref", "refs/tags"), etiket_once)
        self.assertFalse(toplama_guvence.kayit_yolu(self.ayar).exists())
        self.assertFalse((self.kok / ".git" / "yh-arsiv").exists())

    def test_commit_yoksa_ya_da_depo_degilse_hata(self) -> None:
        bos = self._gecici / "bos"
        bos.mkdir()
        ayar = replace(self.ayar, kok=bos)
        with self.assertRaisesRegex(YhHata, "git deposu değil"):
            toplama_guvence.guvence(ayar)
        self.g("init", "-q", "-b", "main", cwd=bos)
        with self.assertRaisesRegex(YhHata, "commit yok"):
            toplama_guvence.guvence(ayar)

    def test_hedef_klasor_ve_cli(self) -> None:
        hedef = self._gecici / "yedek yeri"
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "toplama-guvence", "--hedef", str(hedef)])
        self.assertIn("Yeni güvence alındı", cikti.getvalue())
        self.assertEqual(len(list(hedef.glob("*.bundle"))), 1)
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "toplama-guvence", "--json"])
        self.assertFalse(json.loads(cikti.getvalue())["yeni"])


if __name__ == "__main__":
    unittest.main()
