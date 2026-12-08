"""EKO-KSF-27: sağlayıcı gitea iken origin GitHub kalırsa ya da ana dallar ayrışırsa uyarı."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from yolharitasi.eko import saglik

GITEA_URL = "git@gitea:ornek/depo.git"


def git(kok: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *argv],
        check=True, capture_output=True,
    )


class TestUzakDurum(unittest.TestCase):

    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        kok = Path(d.name)
        self.is_ = kok / "is"
        self.gitea, self.github = kok / "gitea.git", kok / "github.git"
        for yol in (self.is_, self.gitea, self.github):
            yol.mkdir()
        git(self.is_, "init", "-b", "main")
        git(self.gitea, "init", "--bare", "-b", "main")
        git(self.github, "init", "--bare", "-b", "main")
        (self.is_ / ".yolharitasi.toml").write_text('[git]\nsaglayici = "gitea"\n', encoding="utf-8")
        git(self.is_, "add", ".")
        git(self.is_, "commit", "-m", "ilk")
        # ham adres Gitea görünür; insteadOf ağa çıkmadan yerel depoya yönlendirir
        git(self.is_, "config", f"url.{self.gitea.as_posix()}.insteadOf", GITEA_URL)
        git(self.is_, "remote", "add", "origin", GITEA_URL)
        git(self.is_, "remote", "add", "github", self.github.as_posix())
        for yol in (self.gitea, self.github):
            git(self.is_, "push", yol.as_posix(), "main")

    def durum(self) -> str:
        return saglik._uzak_durum(self.is_, "localhost")

    def test_ayni_ise_ok(self):
        self.assertEqual(self.durum(), "OK")

    def test_gitea_geride_ise_uyarir(self):
        git(self.is_, "commit", "--allow-empty", "-m", "yeni")
        git(self.is_, "push", "github", "main")
        self.assertIn("ana dalı farklı", self.durum())

    def test_origin_github_ise_uyarir(self):
        git(self.is_, "remote", "set-url", "origin", "https://github.com/ornek/depo.git")
        self.assertIn("origin Gitea değil", self.durum())

    def test_okunamayan_uzak_uyarir(self):
        git(self.is_, "remote", "set-url", "github", (self.is_ / "yok").as_posix())
        self.assertIn("github ana dalı okunamadı", self.durum())

    def test_saglayici_gitea_degilse_denetlenmez(self):
        (self.is_ / ".yolharitasi.toml").write_text("", encoding="utf-8")
        self.assertEqual(self.durum(), "denetlenmiyor")

    def test_uyari_sagligi_kirletir_ve_gorunur(self):
        (self.is_ / ".yolharitasi.toml").write_text(
            '[git]\nsaglayici = "gitea"\n[eko]\ngitea_adres = "http://localhost:3000"\nssh_port = 2222\n',
            encoding="utf-8",
        )
        git(self.is_, "remote", "set-url", "origin", self.github.as_posix())
        with (
            patch.object(saglik, "_http_durum", return_value="200 OK"),
            patch.object(saglik, "_surum_al", return_value="1"),
            patch.object(saglik, "_ssh_ls_remote", return_value="OK"),
        ):
            s = saglik.git_saglik(self.is_)
        self.assertFalse(s.temiz)
        self.assertIn("uzak: uyarı", saglik.metin(s))


if __name__ == "__main__":
    unittest.main()
