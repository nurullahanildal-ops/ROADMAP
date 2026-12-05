"""Sürüm düzeni (YAY-HER-1k): sürüm numarası her dosyada aynı, CHANGELOG'da o sürümün başlığı var."""

import contextlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import BICIM, __version__, cli, surum, vsix

KOK = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def _json_surum(yol: str) -> str:
    return str(json.loads((KOK / yol).read_text(encoding="utf-8"))["version"])


class SurumTesti(unittest.TestCase):
    def test_semver(self) -> None:
        self.assertRegex(__version__, SEMVER)

    def test_her_dosyada_ayni_surum(self) -> None:
        pyproject = tomllib.loads((KOK / "pyproject.toml").read_text(encoding="utf-8"))
        surumler = {
            "pyproject.toml": pyproject["project"]["version"],
            ".claude-plugin/plugin.json": _json_surum(".claude-plugin/plugin.json"),
            "eklenti/yh-harita/package.json": _json_surum("eklenti/yh-harita/package.json"),
        }
        self.assertEqual({ad: s for ad, s in surumler.items() if s != __version__}, {})

    def test_changelog_surum_basligi(self) -> None:
        metin = (KOK / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [Yayımlanmamış]", metin)
        basliklar = re.findall(r"(?m)^## \[(\d+\.\d+\.\d+)\]", metin)
        self.assertIn(__version__, basliklar)
        self.assertEqual(basliklar[0], __version__, "en yeni sürüm üstte olmalı")
        self.assertEqual(len(basliklar), len(set(basliklar)))

    def test_changelog_bicim_satiri(self) -> None:
        metin = (KOK / "CHANGELOG.md").read_text(encoding="utf-8")
        bolum = metin.split(f"## [{__version__}]", 1)[1].split("\n## ", 1)[0]
        self.assertIn(f"`BICIM = {BICIM}`", bolum)


def _git(kok: Path, *argv: str) -> None:
    kimlik = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(kok), *kimlik, *argv], check=True, capture_output=True)


class YerelKatmanTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_motor_ve_depo(self) -> None:
        self.assertEqual(surum.depo_katmani(self.kok)["durum"], "bilinmiyor")
        _git(self.kok, "init", "-q")
        _git(self.kok, "commit", "-q", "--allow-empty", "-m", "a")
        m = surum.motor(self.kok)
        self.assertEqual(m["surum"], __version__)
        self.assertRegex(m["sha"], r"^[0-9a-f]{4,}$")
        self.assertRegex(m["tarih"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(surum.depo_katmani(self.kok)["ayrinti"], "origin/main yok")
        _git(self.kok, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertEqual(surum.depo_katmani(self.kok)["durum"], "guncel")
        _git(self.kok, "commit", "-q", "--allow-empty", "-m", "b")
        onde = surum.depo_katmani(self.kok)
        self.assertEqual(onde["durum"], "guncel")
        self.assertIn("önde 1 · geride 0", onde["ayrinti"])
        _git(self.kok, "update-ref", "refs/remotes/origin/main", "HEAD")
        _git(self.kok, "reset", "-q", "--soft", "HEAD~1")
        geride = surum.depo_katmani(self.kok)
        self.assertEqual(geride["durum"], "eski")
        self.assertIn("pull --ff-only", geride["yap"])

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_uzak_gunde_bir_ve_yeni_commit(self) -> None:
        uzak, depo, ev = self.kok / "uzak", self.kok / "depo", self.kok / "ev"
        uzak.mkdir()
        _git(uzak, "init", "-q", "-b", "main")
        _git(uzak, "commit", "-q", "--allow-empty", "-m", "a")
        _git(self.kok, "clone", "-q", str(uzak), str(depo))
        self.assertEqual(surum.depo_katmani(depo, ev)["durum"], "guncel")
        onbellek = ev / ".yolharitasi" / "surum.json"
        ilk = next(iter(json.loads(onbellek.read_text(encoding="utf-8")).values()))
        _git(uzak, "commit", "-q", "--allow-empty", "-m", "b")
        # aynı gün: ağa çıkılmaz
        with mock.patch.object(surum, "_ls_remote", side_effect=AssertionError("ağ")):
            self.assertEqual(surum.depo_katmani(depo, ev)["durum"], "guncel")
        yarin = ilk["zaman"] + surum.ARALIK + 1
        sha = surum.uzak_sha(depo, ev, simdi=yarin)
        self.assertNotEqual(sha, ilk["sha"])
        with mock.patch.object(surum.time, "time", return_value=yarin):
            eski = surum.depo_katmani(depo, ev)
            self.assertEqual(eski["durum"], "eski")
            self.assertIn("fetch edilmemiş", eski["ayrinti"])
            self.assertIn("geride 0", eski["ayrinti"])
            self.assertIn("pull --ff-only", eski["yap"])
            # pull sonrası aynı önbellek: güncel
            _git(depo, "pull", "-q", "--ff-only")
            self.assertEqual(surum.depo_katmani(depo, ev)["durum"], "guncel")

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_ag_yoksa_sessiz(self) -> None:
        ev = self.kok / "ev"
        _git(self.kok, "init", "-q")
        _git(self.kok, "commit", "-q", "--allow-empty", "-m", "a")
        _git(self.kok, "update-ref", "refs/remotes/origin/main", "HEAD")
        with mock.patch.object(surum, "_ls_remote", side_effect=AssertionError("ağ")):
            self.assertEqual(surum.uzak_sha(self.kok, ev), "")  # uzak tanımlı değil
        _git(self.kok, "remote", "add", "origin", str(self.kok / "olmayan"))
        k = surum.depo_katmani(self.kok, ev)
        self.assertEqual(k["durum"], "guncel")
        self.assertNotIn("uzakta", k["ayrinti"])
        # başarısız deneme de güne sayılır
        with mock.patch.object(surum, "_ls_remote", side_effect=AssertionError("ağ")):
            self.assertEqual(surum.uzak_sha(self.kok, ev), "")
        (ev / ".yolharitasi" / "surum.json").write_text("bozuk", encoding="utf-8")
        self.assertEqual(surum.uzak_sha(self.kok, ev), "")
        with mock.patch.object(surum.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 5)):
            self.assertEqual(surum._ls_remote(self.kok), "")

    def test_kullanici(self) -> None:
        import kur_kullanici

        cl = self.kok / "claude"
        self.assertEqual(surum.kullanici_katmani(KOK, cl)["durum"], "yok")
        with contextlib.redirect_stdout(io.StringIO()):
            kur_kullanici.kur(KOK, cl, kancalar=False)
        guncel = surum.kullanici_katmani(KOK, cl)
        self.assertEqual(guncel["durum"], "guncel", guncel)
        self.assertIn(__version__, guncel["ayrinti"])
        (cl / "commands" / "yh.md").write_text("eski\n", encoding="utf-8")
        eski = surum.kullanici_katmani(KOK, cl)
        self.assertEqual(eski["durum"], "eski")
        self.assertIn("1 eski", eski["ayrinti"])
        self.assertIn("--guncelle", eski["yap"])

    def test_vsix(self) -> None:
        self.assertEqual(surum.vsix_katmani(KOK, self.kok)["durum"], "yok")
        kurulu = self.kok / ".vscode" / "extensions" / "yh.yh-harita-0.1.0"
        kurulu.mkdir(parents=True)
        self.assertEqual(surum.vsix_katmani(KOK, self.kok)["durum"], "eski")
        bilgi = kurulu / "kaynak.json"
        bilgi.write_text(json.dumps({"ozet": vsix.ozet(KOK / "eklenti" / "yh-harita")}), encoding="utf-8")
        self.assertEqual(surum.vsix_katmani(KOK, self.kok)["durum"], "guncel")
        bilgi.write_text(json.dumps({"ozet": "x"}), encoding="utf-8")
        eski = surum.vsix_katmani(KOK, self.kok)
        self.assertEqual(eski["durum"], "eski")
        self.assertIn("kur --vsix --onay", eski["yap"])

    def test_komut_proje_gerektirmez(self) -> None:
        cikti = io.StringIO()
        with mock.patch.object(cli, "_ayar", side_effect=AssertionError("ayar yüklendi")), \
                mock.patch.object(surum, "uzak_sha", return_value=""), contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.calistir(["--kok", str(self.kok), "surum", "--json"]), 0)
        d = json.loads(cikti.getvalue())
        self.assertEqual(set(d["katmanlar"]), {"depo", "kullanici", "vsix"})
        self.assertEqual(d["eski"], any(k["durum"] == "eski" for k in d["katmanlar"].values()))
        metin = surum.metin(d)
        self.assertEqual(len(metin.splitlines()), 4)
        self.assertTrue(metin.startswith(f"motor: {__version__}"))


if __name__ == "__main__":
    unittest.main()
