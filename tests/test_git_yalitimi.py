"""Testler geliştiricinin git kimliğini görmez (EKO-KSF-33)."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.dosya import gecici_sil


class GitYalitimiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.kok = Path(tempfile.mkdtemp(prefix="yh-git-"))
        self.addCleanup(gecici_sil, self.kok)
        self._git("init", "-q", "uzak")
        self._git("-C", "uzak", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "a")
        self._git("clone", "-q", "uzak", "klon")

    def _git(self, *argv: str) -> None:
        subprocess.run(["git", *argv], cwd=self.kok, check=True, capture_output=True, stdin=subprocess.DEVNULL)

    def _commit(self) -> None:
        self._git("-C", "klon", "commit", "-q", "--allow-empty", "-m", "b")

    def test_kimliksiz_klonda_commit_duser(self) -> None:
        with self.assertRaises(subprocess.CalledProcessError):
            self._commit()

    def test_klona_yazilan_kimlik_yeter(self) -> None:
        self._git("-C", "klon", "config", "user.name", "t")
        self._git("-C", "klon", "config", "user.email", "t@t")
        self._commit()


if __name__ == "__main__":
    unittest.main()
