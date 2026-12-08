"""EKO-KTL-3a: iki yönlü Git denetimi; iki makine yerine tek çıplak depo ve iki klon."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi.eko import kapi
from yolharitasi.hata import YhHata


def _git(kok: Path, *argv: str) -> str:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@t"]
    c = subprocess.run(["git", *kimlik, *argv], cwd=kok, capture_output=True, text=True, check=True)
    return c.stdout.strip()


class IkiYonluGit(unittest.TestCase):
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

    def _denetle(self) -> list[kapi.Kontrol]:
        return kapi.iki_yonlu_git(kapi.yerel_git(self.a), kapi.yerel_git(self.b), iz="deneme")

    def test_esit_klonlar_gecer_ve_iz_birakmaz(self) -> None:
        once = _git(self.ortak, "rev-parse", "main")
        sonuc = self._denetle()
        self.assertEqual([True] * 4, [k.gecti for k in sonuc], sonuc)
        self.assertEqual("", _git(self.ortak, "for-each-ref", "refs/yh"))
        self.assertEqual(once, _git(self.ortak, "rev-parse", "main"))

    def test_geride_kalan_klonda_gorev_agaci_kalir(self) -> None:
        self._commit(self.a, "yeni")
        self.assertEqual([True, True, True, False], [k.gecti for k in self._denetle()])

    def test_ortak_depoya_erisemeyen_klon_kalir(self) -> None:
        _git(self.b, "remote", "set-url", "origin", str(self.b / "yok.git"))
        sonuc = self._denetle()
        self.assertEqual([False, False, False], [k.gecti for k in sonuc[:3]], sonuc)
        self.assertEqual("", _git(self.ortak, "for-each-ref", "refs/yh"))


class SshGit(unittest.TestCase):
    def test_komut_uzak_klonda_calisir(self) -> None:
        bitti = subprocess.CompletedProcess([], 0, "abc\n", "")
        with mock.patch.object(kapi.subprocess, "run", return_value=bitti) as run:
            sonuc = kapi.ssh_git("laptop", r"C:\Projeler\yol haritasi")("rev-parse", "HEAD:")
        self.assertEqual((0, "abc", ""), sonuc)
        self.assertEqual(r'git -C "C:\Projeler\yol haritasi" rev-parse HEAD:', run.call_args.args[0][-1])

    def test_kacis_isteyen_arguman_gonderilmez(self) -> None:
        with mock.patch.object(kapi.subprocess, "run") as run, self.assertRaises(YhHata):
            kapi.ssh_git("laptop", "C:/k")("rev-parse", "HEAD&calc")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
