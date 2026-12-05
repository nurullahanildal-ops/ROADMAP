"""Oturum başı sürüm satırı (EKL-KUR-9a, F-0066): eskiyse tek satır, güncelse hiçbir şey, ağ beklenmez."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kanca, surum


def _git(kok: Path, *argv: str) -> str:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    r = subprocess.run(
        ["git", "-C", str(kok), *kimlik, *argv],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return r.stdout.strip()


@unittest.skipIf(shutil.which("git") is None, "git yok")
class UyariTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.depo, self.ev, self.cl = kok / "depo", kok / "ev", kok / "cl"
        self.depo.mkdir()
        _git(self.depo, "init", "-q")
        _git(self.depo, "commit", "-q", "--allow-empty", "-m", "a")
        _git(self.depo, "update-ref", "refs/remotes/origin/main", "HEAD")
        yama = mock.patch.object(surum, "_arkada_yenile")
        self.yenile = yama.start()
        self.addCleanup(yama.stop)
        ag = mock.patch.object(surum, "_ls_remote", side_effect=AssertionError("oturum başı ağa çıkmaz"))
        ag.start()
        self.addCleanup(ag.stop)

    def _uyari(self) -> str:
        return surum.uyari(self.depo, self.cl, self.ev)

    def _geride(self, n: int) -> None:
        for i in range(n):
            _git(self.depo, "commit", "-q", "--allow-empty", "-m", f"y{i}")
        _git(self.depo, "update-ref", "refs/remotes/origin/main", "HEAD")
        _git(self.depo, "reset", "-q", "--soft", f"HEAD~{n}")

    def _onbellek(self, sha: str, zaman: float) -> None:
        yol = self.ev / ".yolharitasi" / "surum.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(f'{{"{self.depo.resolve().as_posix()}": {{"zaman": {zaman}, "sha": "{sha}"}}}}', encoding="utf-8")

    def test_guncelse_bos(self) -> None:
        self.assertEqual(self._uyari(), "")
        self.yenile.assert_not_called()  # uzak yok

    def test_geride_tek_satir(self) -> None:
        self._geride(2)
        self.assertEqual(self._uyari(), "yh eski (2 commit geride): yh guncelle")

    def test_bayat_onbellek_arkada_yenilenir_ve_okunur(self) -> None:
        _git(self.depo, "remote", "add", "origin", "https://example.invalid/x.git")
        self.assertEqual(self._uyari(), "")
        self.assertEqual(self.yenile.call_count, 1)
        self._onbellek("f" * 40, 0)
        self.assertEqual(self._uyari(), "yh eski (yeni sürüm var): yh guncelle")
        self.assertEqual(self.yenile.call_count, 2)

    def test_taze_onbellek_yenilenmez(self) -> None:
        _git(self.depo, "remote", "add", "origin", "https://example.invalid/x.git")
        self._onbellek(_git(self.depo, "rev-parse", "HEAD"), __import__("time").time())
        self.assertEqual(self._uyari(), "")
        self.yenile.assert_not_called()


class KancaTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.girdi = {"cwd": gecici.name, "source": "startup", "hook_event_name": "SessionStart"}
        ortam = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": gecici.name})
        ortam.start()
        self.addCleanup(ortam.stop)
        os.environ.pop("YH_KOS_SURUCU", None)

    def test_kurulu_olmayan_projede_de_satir(self) -> None:
        with mock.patch.object(surum, "uyari", return_value="yh eski (1 commit geride): yh guncelle"):
            ilk = kanca.baslangic(self.girdi)
            ikinci = kanca.baslangic(self.girdi)
        assert ilk is not None
        self.assertIn("/yh-kur", ilk["systemMessage"])
        self.assertTrue(ilk["systemMessage"].endswith("\nyh eski (1 commit geride): yh guncelle"))
        self.assertEqual(ikinci, {"systemMessage": "yh eski (1 commit geride): yh guncelle"})

    def test_guncelse_hicbir_sey(self) -> None:
        with mock.patch.object(surum, "uyari", return_value=""):
            kanca.baslangic(self.girdi)
            self.assertIsNone(kanca.baslangic(self.girdi))

    def test_resume_surucu_ve_hata_sessiz(self) -> None:
        with mock.patch.object(surum, "uyari", return_value="x") as u:
            self.assertIsNone(kanca.baslangic({**self.girdi, "source": "resume"}))
            with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
                self.assertIsNone(kanca.baslangic(self.girdi))
            u.assert_not_called()
        with mock.patch.object(surum, "uyari", side_effect=RuntimeError):
            sonuc = kanca.baslangic(self.girdi)
        assert sonuc is not None
        self.assertIn("/yh-kur", sonuc["systemMessage"])


if __name__ == "__main__":
    unittest.main()
