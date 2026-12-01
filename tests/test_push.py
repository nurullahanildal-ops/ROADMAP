"""MOT-HRT-33d (F-0026): push: uzak depo ve önde commit sayısı; birleşmemiş gece dalında kapalı; force yok.

Uzak depo geçici klasörde çıplak depo (`file://` değil, yerel yol): ağa çıkılmaz."""

from __future__ import annotations

import contextlib
import io
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import haritaveri, push
from yolharitasi.cli import main
from yolharitasi.hata import YhHata


class PushTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.uzak = self._gecici / "uzak.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.uzak)], check=True)
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("config", "core.autocrlf", "false")
        self.commit("a.txt", "a\n", "ilk")

    def g(self, *a: str, cwd: object = None) -> str:
        r = subprocess.run(
            ["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True
        )
        return r.stdout.strip()

    def commit(self, yol: str, icerik: str, mesaj: str) -> None:
        (self.kok / yol).write_text(icerik, encoding="utf-8", newline="\n")
        self.g("add", yol)
        self.g("commit", "-q", "-m", mesaj)

    def bagla(self) -> None:
        self.g("remote", "add", "origin", str(self.uzak))

    def uzak_uc(self) -> str:
        r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/main"], cwd=self.uzak,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout.strip()

    def test_uzak_yoksa_kapali(self) -> None:
        d = push.sina(self.ayar)
        self.assertFalse(d.hazir)
        self.assertIn("uzak depo yok", d.neden)
        with self.assertRaises(YhHata):
            push.uygula(self.ayar)

    def test_ilk_gonderim_ve_onde_sayisi(self) -> None:
        self.bagla()
        self.commit("b.txt", "b\n", "iki")
        d = push.sina(self.ayar)
        self.assertTrue(d.hazir, d.neden)
        self.assertEqual((d.uzak, d.dal, d.onde, d.ilk), ("origin", "main", 2, True))
        self.assertIn("2 commit", push.metin(d))
        self.assertEqual(self.uzak_uc(), "", "sınama ağa / uzağa yazmaz")
        cikti = push.uygula(self.ayar)
        self.assertIn("Gönderildi", cikti)
        self.assertEqual(self.uzak_uc(), self.g("rev-parse", "main"))
        d = push.sina(self.ayar)
        self.assertFalse(d.hazir)
        self.assertIn("gönderilecek commit yok", d.neden)
        self.commit("c.txt", "c\n", "üç")
        self.assertEqual(push.sina(self.ayar).onde, 1)
        self.assertFalse(push.sina(self.ayar).ilk)

    def test_birlesmemis_gece_dalinda_kapali(self) -> None:
        self.bagla()
        self.g("switch", "-q", "-c", "yh/gece-2026-11-29")
        self.commit("g.txt", "g\n", "gece")
        d = push.sina(self.ayar)
        self.assertIn("birleşmedi", d.neden)
        self.assertIn("yh/gece-2026-11-29", d.neden)
        with self.assertRaises(YhHata):
            push.uygula(self.ayar)
        self.assertEqual(self.uzak_uc(), "")
        dug = {x["ad"]: x for x in haritaveri.kosu_dugmeleri(self.ayar, {"sayi": 0}, False)}
        self.assertFalse(dug["push"]["acik"])
        self.assertIn("birleşmedi", dug["push"]["neden"])

    def test_uzak_ondeyse_kapali_force_yok(self) -> None:
        """Uzağa başka yerden commit gelmiş, yerel ayrışmış: sınama kapalı; zorla denense de git reddeder, uzak değişmez."""
        self.bagla()
        push.uygula(self.ayar)
        baska = self._gecici / "baska"
        subprocess.run(["git", "clone", "-q", str(self.uzak), str(baska)], check=True)
        self.g("config", "user.email", "t@t", cwd=baska)
        self.g("config", "user.name", "t", cwd=baska)
        (baska / "x.txt").write_text("x\n", encoding="utf-8")
        self.g("add", "x.txt", cwd=baska)
        self.g("commit", "-q", "-m", "başka", cwd=baska)
        self.g("push", "-q", "origin", "main", cwd=baska)
        uzak_once = self.uzak_uc()
        self.commit("y.txt", "y\n", "yerel")
        # izleme ucu eski: sınama açık görür, git push ileri saramaz ve reddeder
        self.assertTrue(push.sina(self.ayar).hazir)
        with self.assertRaises(YhHata) as h:
            push.uygula(self.ayar)
        self.assertIn("zorla gönderme yapılmaz", str(h.exception))
        self.assertEqual(self.uzak_uc(), uzak_once, "uzak ezilmedi")
        # fetch sonrası sınama geride sayısını görür ve kapalı
        self.g("fetch", "-q", "origin")
        d = push.sina(self.ayar)
        self.assertEqual((d.onde, d.geride), (1, 1))
        self.assertIn("zorla gönderme yapılmaz", d.neden)

    def test_komutta_force_yok(self) -> None:
        k = push.komut(push.Durum(uzak="origin", dal="main", onde=1))
        self.assertEqual(k, ["push", "--porcelain", "origin", "refs/heads/main:refs/heads/main"])
        for bayrak in push.YASAK:
            self.assertNotIn(bayrak, k)
        self.assertFalse(any(p.startswith("+") for p in k))
        for uzak, dal in (("origin", "+main"), ("--force", "main"), ("-f", "main"), ("", "main")):
            with self.assertRaises(YhHata):
                push.komut(push.Durum(uzak=uzak, dal=dal, onde=1))

    def test_kosu_surerken_kapali(self) -> None:
        self.bagla()
        with mock.patch("yolharitasi.kos.baska_zincir", return_value="zincir gece sürücüsünde"):
            self.assertIn("koşu sürüyor", push.sina(self.ayar).neden)
            with self.assertRaises(YhHata):
                push.uygula(self.ayar)
        self.assertEqual(self.uzak_uc(), "")

    def test_ayardaki_uzak_secilir(self) -> None:
        self.g("remote", "add", "arka", str(self._gecici / "yok.git"))
        self.bagla()
        self.assertEqual(push.uzak_sec(self.ayar), "origin")
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nuzak = "arka"\n', encoding="utf-8", newline="\n")
        self.assertEqual(push.uzak_sec(self.ayar), "arka")

    def test_ret_metinleri(self) -> None:
        self.assertIn("kimlik", push._ret_metni("fatal: Authentication failed for 'https://x'"))
        self.assertIn("ulaşılamadı", push._ret_metni("fatal: unable to access 'https://x': Could not resolve host"))
        self.assertIn("zorla", push._ret_metni(" ! [rejected] main -> main (fetch first)"))

    def test_cli(self) -> None:
        self.bagla()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(main(["--kok", str(self.kok), "push"]), 0)
        self.assertIn("Hazır", cikti.getvalue())
        self.assertEqual(self.uzak_uc(), "", "öneri göndermez")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "push", "uygula"]), 0)
        self.assertEqual(self.uzak_uc(), self.g("rev-parse", "main"))
