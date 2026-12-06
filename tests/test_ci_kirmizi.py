"""EKO-KSF-12: ana dalda kırmızı kalan CI `yh saglik` ve `yh push uygula` çıktısında görünür.

`gh` sahtedir: ağa çıkılmaz."""

from __future__ import annotations

import contextlib
import io
import subprocess
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ci
from yolharitasi.cli import main


def run(sonuc: str, gun: int, ad: str = "CI") -> dict[str, Any]:
    return {"conclusion": sonuc, "createdAt": f"2026-12-{gun:02d}T10:00:00Z", "databaseId": gun, "workflowName": ad}


class CiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("commit", "-q", "--allow-empty", "-m", "ilk")

    def g(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, capture_output=True, check=True)

    def github(self) -> None:
        akis = self.kok / ".github" / "workflows"
        akis.mkdir(parents=True)
        (akis / "ci.yml").write_text("name: CI\n", encoding="utf-8", newline="\n")
        self.g("remote", "add", "origin", "https://github.com/ornek/ornek.git")

    def sahte(self, runlar: Any, isler: Any = None) -> Any:
        def gh(_kok: object, *a: str) -> Any:
            return runlar if a[1] == "list" else {"jobs": isler or []}

        return mock.patch.object(ci, "_gh", side_effect=gh)

    def test_github_degilse_gh_cagrilmaz(self) -> None:
        with mock.patch.object(ci, "_gh") as gh:
            self.assertEqual(ci.uyarilar(self.ayar), [])
        gh.assert_not_called()

    def test_kirmizi_dizi_sayisi_ve_tarihi(self) -> None:
        self.github()
        runlar = [run("failure", 6), run("cancelled", 5), run("timed_out", 4), run("success", 3), run("failure", 2)]
        with self.sahte(runlar, [{"steps": [{"name": "x"}]}]):
            st = ci.uyarilar(self.ayar)
        self.assertEqual(len(st), 1)
        self.assertIn("2 run üst üste", st[0])
        self.assertNotIn("en az", st[0])
        self.assertIn("2026-12-04", st[0])
        self.assertNotIn("kota", st[0])

    def test_adimsiz_ve_hic_yesil_yok(self) -> None:
        self.github()
        with self.sahte([run("failure", 6), run("failure", 5)], [{"steps": []}]):
            st = ci.uyarilar(self.ayar)
        self.assertIn("en az 2 run", st[0])
        self.assertIn("kota / fatura", st[0])

    def test_yesil_is_akisi_susar_oteki_uyarir(self) -> None:
        self.github()
        with self.sahte([run("success", 6), run("failure", 5, "Yayın")]):
            st = ci.uyarilar(self.ayar)
        self.assertEqual(len(st), 1)
        self.assertIn("Yayın", st[0])

    def test_okunamazsa_susmaz(self) -> None:
        self.github()
        with self.sahte(None):
            self.assertIn("okunamadı", ci.uyarilar(self.ayar)[0])

    def test_saglik_komutu_gosterir(self) -> None:
        cikti = io.StringIO()
        with mock.patch.object(ci, "uyarilar", return_value=["CI kırmızı: deneme"]), contextlib.redirect_stdout(cikti):
            main(["--kok", str(self.kok), "saglik"])
        self.assertIn("- CI kırmızı: deneme", cikti.getvalue())
        self.assertNotIn("saglik: temiz", cikti.getvalue())

    def test_push_sonrasi_gosterir(self) -> None:
        uzak = self._gecici / "uzak.git"
        subprocess.run(["git", "init", "-q", "--bare", str(uzak)], check=True, capture_output=True)
        self.g("remote", "add", "origin", str(uzak))
        cikti = io.StringIO()
        with mock.patch.object(ci, "uyarilar", return_value=["CI kırmızı: deneme"]), contextlib.redirect_stdout(cikti):
            main(["--kok", str(self.kok), "push", "uygula"])
        self.assertIn("Gönderildi", cikti.getvalue())
        self.assertIn("CI kırmızı: deneme", cikti.getvalue())
