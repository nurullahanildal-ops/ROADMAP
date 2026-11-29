"""MOT-HRT-39 / 34c (F-0026): dört işlem geçici depoda uçtan uca: Commit et, Ana dala birleştir, Özel depo aç, Push et.

Gerçek ağ yok: uzak depo geçici klasörde çıplak yerel depo; gh çağrısı taklit (uzak bağlantıyı o çıplak depoya ekler)."""

from __future__ import annotations

import subprocess
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import birlestir, depo, gonder, push
from yolharitasi.hata import YhHata

GH = "C:/sahte/gh.exe"
GERCEK = subprocess.run
GECE = "yh/gece-2026-11-29"


class UcTanUcaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yama = mock.patch("yolharitasi.gizlilik.terimler", return_value={"gizlisozcuk"})
        yama.start()
        self.addCleanup(yama.stop)
        self.uzak = self._gecici / "uzak.git"
        GERCEK(["git", "init", "-q", "--bare", "-b", "main", str(self.uzak)], check=True)
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("config", "core.autocrlf", "false")
        self.yaz("cekirdek/ilk.txt", "a\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> str:
        r = GERCEK(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def yaz(self, yol: str, icerik: str) -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def sahte_gh(self, k: list[str], *a: Any, **kw: Any) -> Any:
        if k[0] != GH:
            return GERCEK(k, *a, **kw)
        self.assertIn("--private", k)
        self.g("remote", "add", k[k.index("--remote") + 1], str(self.uzak))
        return subprocess.CompletedProcess(k, 0, "", "")

    def uzak_uc(self) -> str:
        r = GERCEK(["git", "rev-parse", "--verify", "--quiet", "refs/heads/main"], cwd=self.uzak,
                   capture_output=True, text=True)
        return r.stdout.strip()

    def test_dort_islem_sirayla(self) -> None:
        # gece dalında iş yapılmış, commit'lenmemiş dosyalar var (biri gizli)
        self.g("switch", "-q", "-c", GECE)
        self.yaz("çekirdek/ses.py", "x = 1\n")
        self.yaz("serbest.txt", "kimsenin\n")
        self.yaz(".env", "ANAHTAR=1\n")

        # 0. önkoşul: uzak yok, push kapalı
        self.assertIn("uzak depo yok", push.sina(self.ayar).neden)

        # 1. Commit et: öneri salt okur; uygula gizli dosyayı almaz, sahipsiz yalnız istenirse girer
        once = self.g("status", "--porcelain", "-uall")
        o = gonder.oner(self.ayar, self.harita())
        self.assertEqual(self.g("status", "--porcelain", "-uall"), once, "öneri depoya dokunmaz")
        self.assertIn(".env", [y for y, _ in o.gizli])
        u = gonder.uygula(self.ayar, self.harita(), sahipsiz=["serbest.txt"])
        self.assertFalse(u.hata, u.hata)
        self.assertTrue(u.yapilan)
        izli = set(self.g("-c", "core.quotepath=false", "ls-files").splitlines())
        self.assertIn("serbest.txt", izli)
        self.assertIn("çekirdek/ses.py", izli)
        self.assertNotIn(".env", izli, "gizli dosya hiç commit'e girmez")
        self.assertEqual(self.uzak_uc(), "", "commit uzağa göndermez")

        # 2. Ana dala birleştir: gece dalı ana dala girer, arşiv etiketi kalır, push yok
        s = birlestir.sina(self.ayar)
        self.assertFalse(s.neden, s.neden)
        self.assertFalse(s.cakisma)
        cikti = birlestir.uygula(self.ayar)
        self.assertIn("Birleştirildi", cikti)
        self.assertEqual(self.g("symbolic-ref", "--short", "HEAD"), "main")
        self.assertEqual(birlestir.birlesmemis(self.ayar, "main"), [])
        self.assertTrue(self.g("tag", "--list"), "arşiv etiketi var")
        self.assertEqual(self.uzak_uc(), "", "birleştirme uzağa göndermez")

        # 3. Özel depo aç: gizli depo, uzak bağlantı eklenir, commit gönderilmez
        with mock.patch("yolharitasi.depo.gh_yolu", return_value=GH), \
                mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh):
            d = depo.sina(self.ayar)
            self.assertFalse(d.neden, d.neden)
            self.assertIn("origin", depo.uygula(self.ayar) and self.g("remote").split())
        self.assertEqual(self.uzak_uc(), "", "depo açmak commit göndermez")
        with self.assertRaises(YhHata):  # ikinci kez açılmaz
            depo.uygula(self.ayar)

        # 4. Push et: ilk gönderim, uzak ucu yerelle aynı; sonra gönderilecek commit kalmaz
        p = push.sina(self.ayar)
        self.assertTrue(p.hazir, p.neden)
        self.assertTrue(p.ilk)
        self.assertIn("Gönderildi", push.uygula(self.ayar))
        self.assertEqual(self.uzak_uc(), self.g("rev-parse", "main"))
        self.assertIn("gönderilecek commit yok", push.sina(self.ayar).neden)
        # gizli dosya uzağa hiç gitmedi
        uzak_dosyalar = GERCEK(["git", "ls-tree", "-r", "--name-only", "main"], cwd=self.uzak,
                               capture_output=True, text=True).stdout.split()
        self.assertNotIn(".env", uzak_dosyalar)
        self.assertIn("serbest.txt", uzak_dosyalar)

    def test_birlesmeden_push_kapali(self) -> None:
        """Sıra atlanamaz: gece dalı birleşmeden push kapalı, uzak boş kalır."""
        self.g("switch", "-q", "-c", GECE)
        self.yaz("çekirdek/ses.py", "x = 1\n")
        gonder.uygula(self.ayar, self.harita())
        self.g("remote", "add", "origin", str(self.uzak))
        self.assertIn("birleşmedi", push.sina(self.ayar).neden)
        with self.assertRaises(YhHata):
            push.uygula(self.ayar)
        self.assertEqual(self.uzak_uc(), "")
