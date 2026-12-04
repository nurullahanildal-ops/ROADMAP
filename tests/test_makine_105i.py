"""MOT-KOS-105i: `yh makine kur --onay` boş uzak kökü ilk itmeyle doldurur (sahte ssh; ilk itme gerçek yerel git ile)."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import makine, uzak_ssh
from yolharitasi.makine import Makine

M = Makine(ad="ikinci", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti")
URL = "kul@ana:D:/proje"
TABAN = ["YH|kok|olustu|D:/proje", "YH|cikti|olustu|D:/cikti", "YH|depo|olustu|D:/proje", "YH|ayar|ok|updateInstead"]


def _uzak(*ek: str):
    cikti = "\n".join(TABAN + list(ek))
    return lambda m, betik, *a, **k: uzak_ssh.Sonuc(0, cikti, "")


class SahteGit:
    def __init__(self, push_kod: int = 0, head: bool = True, kirli: bool = False) -> None:
        self.ayar: dict[str, str] = {}
        self.push_kod, self.head, self.kirli = push_kod, head, kirli
        self.cagrilar: list[list[str]] = []

    def __call__(self, kok, argv):
        self.cagrilar.append(argv)
        if argv[:2] == ["remote", "get-url"]:
            return (0, self.ayar["remote"]) if "remote" in self.ayar else (2, "")
        if argv[:2] == ["remote", "add"]:
            self.ayar["remote"] = argv[3]
            return 0, ""
        if argv[:3] == ["config", "--local", "--get"]:
            return (0, self.ayar["ssh"]) if "ssh" in self.ayar else (1, "")
        if argv[:2] == ["config", "--local"]:
            self.ayar["ssh"] = argv[3]
            return 0, ""
        if argv[:1] == ["rev-parse"]:
            return (0, "abc") if self.head else (1, "")
        if argv[:1] == ["push"]:
            return self.push_kod, "" if self.push_kod == 0 else "remote: error\n! [remote rejected] main (dirty)"
        if argv[:2] == ["status", "--porcelain"]:
            return 0, " M a.txt" if self.kirli else ""
        return 1, "?"

    def itmeler(self) -> list[list[str]]:
        return [c for c in self.cagrilar if c[:1] == ["push"]]


def _adim(adimlar, ad):
    return {a.ad: a for a in adimlar}[ad]


class IlkItme(unittest.TestCase):
    def test_bos_uzak_itilir(self) -> None:
        g = SahteGit()
        a = makine.kur(M, Path("."), _uzak("YH|icerik|bos|master"), g, True)
        self.assertEqual(g.itmeler(), [["push", "ikinci", "HEAD:refs/heads/master"]])
        self.assertEqual(_adim(a, "ilk-itme").durum, "yapildi")
        self.assertNotIn("icerik", [x.ad for x in a])
        self.assertTrue(makine.kur_raporu(M, a).endswith("sonuç: kurulu"))

    def test_dolu_uzak_itilmez(self) -> None:
        g = SahteGit()
        a = makine.kur(M, Path("."), _uzak("YH|icerik|var|main"), g, True)
        self.assertEqual(g.itmeler(), [])
        self.assertEqual(_adim(a, "ilk-itme").durum, "var")

    def test_itme_hatasi_raporda(self) -> None:
        a = makine.kur(M, Path("."), _uzak("YH|icerik|bos|main"), SahteGit(push_kod=1), True)
        b = _adim(a, "ilk-itme")
        self.assertEqual(b.durum, "hata")
        self.assertIn("remote rejected", b.ayrinti)
        self.assertIn("tamamlanmadı", makine.kur_raporu(M, a))

    def test_yerel_commit_yok(self) -> None:
        g = SahteGit(head=False)
        a = makine.kur(M, Path("."), _uzak("YH|icerik|bos|main"), g, True)
        self.assertEqual(_adim(a, "ilk-itme").durum, "hata")
        self.assertEqual(g.itmeler(), [])

    def test_kirli_uyarisi(self) -> None:
        a = makine.kur(M, Path("."), _uzak("YH|icerik|bos|main"), SahteGit(kirli=True), True)
        self.assertIn("commit'lenmemiş", _adim(a, "ilk-itme").ayrinti)

    def test_tuhaf_dal_itilmez(self) -> None:
        for dal in ("", "-x", "a..b", "a b"):
            g = SahteGit()
            a = makine.kur(M, Path("."), _uzak(f"YH|icerik|bos|{dal}"), g, True)
            self.assertEqual(_adim(a, "ilk-itme").durum, "hata", dal)
            self.assertEqual(g.itmeler(), [], dal)

    def test_yerel_hata_varsa_itilmez(self) -> None:
        g = SahteGit()
        g.ayar["remote"] = "ssh://baska/x"
        a = makine.kur(M, Path("."), _uzak("YH|icerik|bos|main"), g, True)
        self.assertEqual(g.itmeler(), [])
        self.assertNotIn("ilk-itme", [x.ad for x in a])

    def test_betik_ve_plan(self) -> None:
        self.assertIn("Say icerik", makine.kur_betigi(M))
        self.assertTrue(any("ilk itme" in x for x in makine.kur_plani(M)))


def _git(kok: Path, *argv: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=env, check=False)


class GercekGitIlkItme(unittest.TestCase):
    """Uzak yerine yerel klasör: `updateInstead` ile boş (doğmamış dallı) depoya itme çalışma ağacını doldurur."""

    def test_bos_uzak_kok_dolar(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            yerel, uzak = Path(t, "yerel"), Path(t, "uzak")
            yerel.mkdir()
            uzak.mkdir()
            _git(yerel, "init", "-q")
            (yerel / "motor").mkdir()
            (yerel / "motor" / "a.py").write_text("x = 1\n", encoding="utf-8")
            _git(yerel, "add", ".")
            self.assertEqual(_git(yerel, "commit", "-q", "-m", "ilk").returncode, 0)
            _git(uzak, "init", "-q")
            _git(uzak, "config", "receive.denyCurrentBranch", "updateInstead")
            dal = _git(uzak, "symbolic-ref", "--short", "-q", "HEAD").stdout.strip()

            def git(kok, argv):
                if argv[:1] == ["push"]:
                    argv = ["push", str(uzak), *argv[2:]]
                if argv[:2] == ["remote", "get-url"]:
                    return 0, URL
                if argv[:3] == ["config", "--local", "--get"]:
                    return 0, makine.SSH_KOMUTU
                return makine._yerel_git(kok, argv)

            a = makine.kur(M, yerel, _uzak(f"YH|icerik|bos|{dal}"), git, True)
            self.assertEqual(_adim(a, "ilk-itme").durum, "yapildi", _adim(a, "ilk-itme").ayrinti)
            self.assertTrue((uzak / "motor" / "a.py").is_file())


if __name__ == "__main__":
    unittest.main()
