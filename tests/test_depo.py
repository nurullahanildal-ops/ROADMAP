"""MOT-HRT-33e (F-0026): Özel depo aç: gh ile gizli depo ve uzak bağlantı; gh yoksa Türkçe adımlar.

gh gerçek çağrılmaz, ağa çıkılmaz: `shutil.which` ve `subprocess.run` (yalnız gh çağrısı) taklit edilir."""

from __future__ import annotations

import contextlib
import io
import subprocess
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import depo
from yolharitasi.cli import main
from yolharitasi.hata import YhHata

GH = "C:/sahte/gh.exe"
GERCEK = subprocess.run


class DepoTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        (self.kok / "a.txt").write_text("a\n", encoding="utf-8", newline="\n")
        self.g("add", "a.txt")
        self.g("commit", "-q", "-m", "ilk")
        self.cagri: list[list[str]] = []
        self.ortam: dict[str, str] = {}

    def g(self, *a: str) -> str:
        r = GERCEK(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def sahte_gh(self, rc: int = 0, hata: str = "", uzak_ekle: bool = True) -> Any:
        def calis(k: list[str], *a: Any, **kw: Any) -> Any:
            if k[0] != GH:
                return GERCEK(k, *a, **kw)
            self.cagri.append(list(k))
            self.ortam = dict(kw.get("env") or {})
            if rc == 0 and uzak_ekle:
                self.g("remote", "add", k[k.index("--remote") + 1], f"https://github.com/kisi/{k[3]}.git")
            return subprocess.CompletedProcess(k, rc, "", hata)

        return calis

    def which(self, var: bool = True) -> Any:
        return mock.patch("yolharitasi.depo.gh_yolu", return_value=GH if var else "")

    def test_ad_uretimi(self) -> None:
        self.assertEqual(depo.ad_uret("proje kökü"), "proje-koku")
        self.assertEqual(depo.ad_uret("Çiğ Şöğüt!! ışık"), "Cig-Sogut-isik")
        self.assertEqual(depo.ad_uret("..."), "proje")

    def test_sinama_salt_okur_gh_cagirmaz(self) -> None:
        with self.which(), mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh()):
            d = depo.sina(self.ayar)
            m = depo.metin(d)
        self.assertTrue(d.hazir, d.neden)
        self.assertEqual((d.ad, d.uzak), ("proje-koku", "origin"))
        self.assertIn("gizli depo `proje-koku`", m)
        self.assertIn("yh depo ac", m)
        self.assertEqual(self.cagri, [], "sınama gh çağırmaz")
        self.assertEqual(self.g("remote"), "")

    def test_gh_yoksa_turkce_adimlar_hicbir_sey_yapmaz(self) -> None:
        with self.which(False):
            d = depo.sina(self.ayar)
            self.assertFalse(d.hazir)
            self.assertEqual(d.neden, "")
            m = depo.metin(d)
            for parca in ("gh) bulunamadı", "winget install --id GitHub.cli", "gh auth login", "Private",
                          "git remote add origin https://github.com/<kullanıcı>/proje-koku.git"):
                self.assertIn(parca, m)
            with self.assertRaises(YhHata) as h:
                depo.uygula(self.ayar)
        self.assertIn("gh auth login", str(h.exception))
        self.assertEqual(self.g("remote"), "")

    def test_ac_gizli_depo_ve_uzak_baglanti(self) -> None:
        with self.which(), mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh()):
            cikti = depo.uygula(self.ayar)
        self.assertEqual(len(self.cagri), 1)
        k = self.cagri[0]
        self.assertEqual(k[:4], [GH, "repo", "create", "proje-koku"])
        self.assertIn("--private", k)
        for yasak in ("--public", "--internal", "--push", "--clone"):
            self.assertNotIn(yasak, k)
        self.assertEqual(k[k.index("--source") + 1], str(self.kok))
        self.assertEqual(k[k.index("--remote") + 1], "origin")
        self.assertEqual(self.ortam.get("GH_PROMPT_DISABLED"), "1")
        self.assertEqual(self.ortam.get("GIT_TERMINAL_PROMPT"), "0")
        self.assertIn("Gizli depo açıldı", cikti)
        self.assertIn("https://github.com/kisi/proje-koku.git", cikti)
        self.assertIn("Push et", cikti)
        # uzak artık var: ikinci açma kapalı, push kapısı artık uzak yok demez
        d = depo.sina(self.ayar)
        self.assertIn("uzak depo zaten var (origin", d.neden)
        from yolharitasi import push

        self.assertNotIn("uzak depo yok", push.sina(self.ayar).neden)

    def test_uzak_zaten_varsa_kapali(self) -> None:
        self.g("remote", "add", "yedek", "https://ornek.invalid/x.git")
        with self.which(), mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh()):
            d = depo.sina(self.ayar)
            self.assertIn("uzak depo zaten var (yedek", d.neden)
            with self.assertRaises(YhHata):
                depo.uygula(self.ayar)
        self.assertEqual(self.cagri, [])

    def test_ad_ve_ayar_uzak(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[kos]\nuzak = "github"\n', encoding="utf-8", newline="\n")
        with self.which(), mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh()):
            depo.uygula(self.ayar, "kisi/ozel-is")
        k = self.cagri[0]
        self.assertEqual(k[3], "kisi/ozel-is")
        self.assertEqual(k[k.index("--remote") + 1], "github")
        self.assertIn("github", self.g("remote").split())

    def test_gecersiz_ad_reddedilir(self) -> None:
        for ad in ("-x", "--public", "a b", "kisi/../x/y", ".gizli"):
            with self.which():
                d = depo.sina(self.ayar, ad)
            self.assertIn("depo adı geçersiz", d.neden, ad)
        d = depo.Durum(ad="--public", gh=GH)
        with self.assertRaises(YhHata):
            depo.komut(d, str(self.kok))

    def test_gh_ret_metinleri(self) -> None:
        durumlar = [
            ("To get started with GitHub CLI, please run:  gh auth login", "gh auth login"),
            ("GraphQL: Name already exists on this account (createRepository)", "zaten var"),
            ("error connecting to api.github.com", "ulaşılamadı"),
        ]
        for hata, beklenen in durumlar:
            self.cagri.clear()
            with self.which(), mock.patch("yolharitasi.depo.subprocess.run",
                                          side_effect=self.sahte_gh(rc=1, hata=hata)), self.assertRaises(YhHata) as h:
                depo.uygula(self.ayar)
            self.assertIn(beklenen, str(h.exception))
            self.assertEqual(self.g("remote"), "")

    def test_gh_uzagi_eklemezse_hata(self) -> None:
        with self.which(), mock.patch("yolharitasi.depo.subprocess.run",
                                      side_effect=self.sahte_gh(uzak_ekle=False)), self.assertRaises(YhHata) as h:
            depo.uygula(self.ayar)
        self.assertIn("git remote add origin", str(h.exception))

    def test_kosu_surerken_kapali(self) -> None:
        with self.which(), mock.patch("yolharitasi.kos.baska_zincir", return_value="gece"):
            d = depo.sina(self.ayar)
        self.assertIn("koşu sürüyor", d.neden)

    def test_cli(self) -> None:
        out = io.StringIO()
        with self.which(), mock.patch("yolharitasi.kos.baska_zincir", return_value=""), \
                contextlib.redirect_stdout(out):
            rc = main(["--kok", str(self.kok), "depo"])
        self.assertEqual(rc or 0, 0)
        self.assertIn("Hazır: GitHub'da gizli depo", out.getvalue())
        out = io.StringIO()
        with self.which(), mock.patch("yolharitasi.kos.baska_zincir", return_value=""), \
                mock.patch("yolharitasi.depo.subprocess.run", side_effect=self.sahte_gh()), \
                contextlib.redirect_stdout(out):
            main(["--kok", str(self.kok), "depo", "ac", "--ad", "yeni-ad"])
        self.assertIn("Gizli depo açıldı: yeni-ad", out.getvalue())
