"""MOT-BAS-31a: toplama git envanteri: dal (önde / geride, birleşmiş, squash, rebase, uzak), stash, worktree, commit'siz iş."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, toplama, toplama_git

SIMDI = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
TARIH = "2026-11-19T12:00:00+00:00"  # SIMDI'den 10 gün önce


@unittest.skipIf(shutil.which("git") is None, "git yok")
class GitEnvanterTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        tarih = mock.patch.dict(os.environ, {"GIT_AUTHOR_DATE": TARIH, "GIT_COMMITTER_DATE": TARIH})
        tarih.start()
        self.addCleanup(tarih.stop)
        self.g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
            self.g("config", k, v)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")
        self.commit("ana.txt", "a\n", "ana")

    def g(self, *a: str, cwd: Path | None = None) -> str:
        r = subprocess.run(["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def commit(self, yol: str, icerik: str, mesaj: str) -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")
        self.g("add", yol)
        self.g("commit", "-q", "-m", mesaj)

    def dagit(self) -> None:
        """Birleşmiş, squash-birleşmiş, cherry-pick'lenmiş ve benzersiz dal; bir stash, bir worktree, commit'siz iş."""
        self.g("checkout", "-q", "-b", "birlesmis")
        self.commit("b.txt", "b\n", "b")
        self.g("checkout", "-q", "main")
        self.g("merge", "-q", "--no-ff", "-m", "birleştir", "birlesmis")
        self.g("checkout", "-q", "-b", "ezik")
        self.commit("s1.txt", "1\n", "s1")
        self.commit("s2.txt", "2\n", "s2")
        self.g("checkout", "-q", "main")
        self.g("merge", "-q", "--squash", "ezik")
        self.g("commit", "-q", "-m", "squash")
        self.g("checkout", "-q", "-b", "secilmis", "HEAD~1")  # ana dal önde: cherry-pick aynı sha'yı üretmesin
        self.commit("c.txt", "c\n", "c")
        uc = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        self.g("cherry-pick", uc)
        self.g("checkout", "-q", "-b", "özel/yeni-iş")
        self.commit("yeni/u.txt", "u\n", "u1")
        self.commit("yeni/v.txt", "v\n", "u2")
        self.g("checkout", "-q", "main")
        self.commit("ana2.txt", "x\n", "ana ilerledi")
        (self.kok / "ana.txt").write_text("stash\n", encoding="utf-8")
        (self.kok / "izsiz_stash.txt").write_text("i\n", encoding="utf-8")
        self.g("stash", "push", "-q", "-u", "-m", "yarım deneme")
        self.wt = self._gecici / "wt kolu"
        self.g("worktree", "add", "-q", "-b", "kol", str(self.wt))
        (self.wt / "kolda.txt").write_text("k\n", encoding="utf-8")
        (self.kok / "ana.txt").write_text("değişti\n", encoding="utf-8")
        (self.kok / "hazir.txt").write_text("h\n", encoding="utf-8")
        self.g("add", "hazir.txt")
        (self.kok / "yeni dosya ğ.txt").write_text("y\n", encoding="utf-8")

    def env(self) -> dict:
        return toplama_git.envanter(self.ayar, simdi=SIMDI)

    def test_dallar(self) -> None:
        self.dagit()
        e = self.env()
        self.assertEqual(e["ana"], "main")
        d = {x["ad"]: x for x in e["dal"]}
        self.assertEqual(sorted(d), ["birlesmis", "ezik", "kol", "secilmis", "özel/yeni-iş"])
        self.assertEqual((d["birlesmis"]["onde"], d["birlesmis"]["birlesme"]), (0, "birlesmis"))
        self.assertGreater(d["birlesmis"]["geride"], 0)
        self.assertEqual((d["ezik"]["onde"], d["ezik"]["birlesme"], d["ezik"]["icerik_yolu"]), (2, "icerik_anada", "squash"))
        self.assertEqual((d["secilmis"]["birlesme"], d["secilmis"]["icerik_yolu"]), ("icerik_anada", "cherry"))
        u = d["özel/yeni-iş"]
        self.assertEqual((u["onde"], u["geride"], u["birlesme"]), (2, 1, "birlesmemis"))
        self.assertEqual(u["dosyalar"], ["yeni/u.txt", "yeni/v.txt"])
        self.assertEqual(u["yas_gun"], 10)
        self.assertEqual(len(u["uc"]), 7)

    def test_stash_worktree_commitsiz(self) -> None:
        self.dagit()
        e = self.env()
        (s,) = e["stash"]
        self.assertEqual((s["ad"], s["dal"], s["taban_anada"], s["yas_gun"]), ("stash@{0}", "main", True, 10))
        self.assertIn("ana.txt", s["dosyalar"])
        self.assertIn("izsiz_stash.txt", s["dosyalar"])  # izlenmeyen dosya da stash'te sayılır
        (w,) = e["worktree"]
        self.assertEqual(Path(w["ad"]).resolve(), self.wt.resolve())
        self.assertEqual((w["dal"], w["commitsiz"], w["dosyalar"], w["budanabilir"]), ("kol", 1, ["kolda.txt"], False))
        c = e["commitsiz"]
        self.assertEqual((c["hazir"], c["degisik"], c["izsiz"]), (1, 1, 1))
        self.assertIn("yeni dosya ğ.txt", c["dosyalar"])  # Türkçe harf ve boşluk kaçışsız

    def test_ayrik_head_hicbir_dalda_degil(self) -> None:
        self.g("checkout", "-q", "--detach")
        self.commit("kayip.txt", "k\n", "ayrık iş")
        d = {x["ad"]: x for x in self.env()["dal"]}
        self.assertEqual((d["(ayrık HEAD)"]["onde"], d["(ayrık HEAD)"]["yer"]), (1, "ayrik"))
        self.g("checkout", "-q", "-b", "kurtarildi")
        self.assertNotIn("(ayrık HEAD)", {x["ad"] for x in self.env()["dal"]})

    def test_uzak_izleyici_ve_yalniz_uzak_dal(self) -> None:
        uzak = self._gecici / "uzak.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(uzak)], check=True)
        self.g("remote", "add", "origin", str(uzak))
        self.g("push", "-q", "-u", "origin", "main")
        self.g("checkout", "-q", "-b", "izli")
        self.commit("i.txt", "i\n", "i")
        self.g("push", "-q", "-u", "origin", "izli")
        self.commit("i2.txt", "i\n", "i2")
        self.g("checkout", "-q", "-b", "yalniz-uzak", "main")
        self.commit("z.txt", "z\n", "z")
        self.g("push", "-q", "origin", "yalniz-uzak")
        self.g("checkout", "-q", "main")
        self.g("branch", "-q", "-D", "yalniz-uzak")
        d = {x["ad"]: x for x in self.env()["dal"]}
        self.assertEqual(d["izli"]["uzak"], {"ad": "origin/izli", "onde": 1, "geride": 0})
        self.assertNotIn("origin/izli", d)  # yerelde izlenen uzak dal ayrıca sayılmaz
        self.assertEqual((d["origin/yalniz-uzak"]["yer"], d["origin/yalniz-uzak"]["onde"]), ("uzak", 1))
        self.assertNotIn("origin/main", d)

    def test_salt_okuma_ref_ve_agac_degismez(self) -> None:
        self.dagit()
        once = (
            self.g("for-each-ref"),
            self.g("status", "--porcelain", "-uall"),
            self.g("stash", "list"),
            self.g("count-objects", "-v"),
        )
        self.env()
        sonra = (
            self.g("for-each-ref"),
            self.g("status", "--porcelain", "-uall"),
            self.g("stash", "list"),
            self.g("count-objects", "-v"),
        )
        self.assertEqual(once, sonra)

    def test_kalem_no_kararli_ve_gecerli(self) -> None:
        self.dagit()
        a = toplama_git.kalemler(self.env())
        b = toplama_git.kalemler(self.env())
        self.assertEqual([k["id"] for k in a], [k["id"] for k in b])
        self.assertEqual(len({k["id"] for k in a}), len(a))
        self.assertTrue(all(toplama._KALEM.match(k["id"]) for k in a))
        self.assertIn("dal.ezik", [k["id"] for k in a])
        uzun = toplama_git.kalem_no("dal", "ç" * 200)
        self.assertTrue(toplama._KALEM.match(uzun))

    def test_yaz_panel_ve_obur_turler_korunur(self) -> None:
        self.dagit()
        yol = toplama.veri_yolu(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(
            json.dumps(
                {
                    "envanter": {"dal": 9, "olu_kod": 2},
                    "kalemler": [
                        {"id": "eski-dal", "tur": "dal", "ad": "silinmiş"},
                        {"id": "O-1", "tur": "olu_kod", "ad": "x.py"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama-envanter"]), 0)
        p = toplama.panel(self.ayar)
        assert p is not None
        say = {s["tur"]: s["sayi"] for s in p["sayilar"]}  # commitsiz 3; toplama.json yh kaydı, sayılmaz (MOT-BAS-58)
        self.assertEqual((say["dal"], say["stash"], say["worktree"], say["commitsiz"], say["olu_kod"]), (5, 1, 1, 3, 2))
        ids = [k["id"] for k in p["kalemler"]]
        self.assertIn("O-1", ids)
        self.assertNotIn("eski-dal", ids)  # git türleri baştan yazılır
        ezik = next(k for k in p["kalemler"] if k["id"] == "dal.ezik")
        self.assertIn("içeriği ana dalda (squash)", ezik["ozet"])
        self.assertEqual(ezik["oneri"], "kisiye")
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama", "onay", "dal.ezik"]), 0)
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama-envanter"]), 0)
        self.assertEqual(next(k for k in toplama.panel(self.ayar)["kalemler"] if k["id"] == "dal.ezik")["karar"], "onay")

    def test_yazma_bayragi_dosya_yazmaz(self) -> None:
        self.assertEqual(cli.main(["--kok", str(self.kok), "toplama-envanter", "--yazma"]), 0)
        self.assertFalse(toplama.veri_yolu(self.ayar).exists())

    def test_depo_degil(self) -> None:
        from types import SimpleNamespace

        from yolharitasi.hata import YhHata

        bos = self._gecici / "bos"
        bos.mkdir()
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self._gecici)}), self.assertRaises(YhHata):
            toplama_git.envanter(SimpleNamespace(kok=bos, ham={}), simdi=SIMDI)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
