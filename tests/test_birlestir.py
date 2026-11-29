"""MOT-HRT-33c (F-0026): gece dalını ana dala birleştir; sınama dokunmaz, arşiv etiketi kalır, çakışmada hiçbir şey
değişmez, yarıda tutmayan adım geri alınır."""

from __future__ import annotations

import contextlib
import io
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import birlestir
from yolharitasi.cli import main
from yolharitasi.hata import YhHata

GECE = "yh/gece-2026-11-29"


class BirlestirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("config", "core.autocrlf", "false")
        self.yaz("ortak.txt", "a\nb\nc\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> str:
        r = subprocess.run(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def durum(self) -> str:
        """İş ağacı durumu; yh'nin kendi olay günlüğü (`_durum`) hariç."""
        return self.g("status", "--porcelain", "--", ".", ":!yol-haritasi/_durum")

    def yaz(self, yol: str, icerik: str) -> None:
        (self.kok / yol).write_text(icerik, encoding="utf-8", newline="\n")

    def commit(self, yol: str, icerik: str, mesaj: str) -> None:
        self.yaz(yol, icerik)
        self.g("add", yol)
        self.g("commit", "-q", "-m", mesaj)

    def gece_ac(self, n: int = 2) -> None:
        self.g("switch", "-q", "-c", GECE)
        for i in range(n):
            self.commit(f"madde{i}.txt", f"iş {i}\n", f"yh kos: madde {i}")

    def resim(self) -> tuple[str, str, str, str]:
        """Depo hâli: tüm ref'ler, HEAD, iş ağacı durumu, iş ağacındaki dosya içerikleri."""
        icerik = "|".join(f"{p.name}={p.read_text(encoding='utf-8')}" for p in sorted(self.kok.glob("*.txt")) if p.is_file())
        return self.g("show-ref"), self.g("symbolic-ref", "HEAD"), self.durum(), icerik

    def test_sina_dokunmaz_uygula_birlestirir(self) -> None:
        """Gece dalındayken: sınama hiçbir şey değiştirmez; uygula iki ebeveynli commit, arşiv etiketi, ana dala
        geçiş, gece dalı silinir; commit'lenmemiş dosya yerinde kalır; push yok."""
        self.gece_ac()
        uc = self.g("rev-parse", "HEAD")
        self.yaz("kirli.txt", "commit'lenmemiş\n")
        once = self.resim()
        d = birlestir.sina(self.ayar)
        self.assertEqual(self.resim(), once, "sınama dokunmaz")
        self.assertTrue(d.hazir, d)
        self.assertEqual((d.kaynak, d.hedef, d.onde), (GECE, "main", 2))
        self.assertIn("Hazır", birlestir.metin(d))

        cikti = birlestir.uygula(self.ayar)
        self.assertIn("Birleştirildi", cikti)
        self.assertEqual(self.g("symbolic-ref", "--short", "HEAD"), "main")
        self.assertEqual(len(self.g("rev-list", "--parents", "-1", "main").split()), 3, "--no-ff: iki ebeveyn")
        self.assertEqual(self.g("rev-parse", "main^2"), uc)
        self.assertEqual(self.g("rev-parse", "yh/arsiv/gece-2026-11-29^{commit}"), uc, "arşiv etiketi gece ucunda")
        self.assertEqual(self.g("branch", "--list", GECE), "", "gece dalı silindi")
        self.assertEqual((self.kok / "kirli.txt").read_text(encoding="utf-8"), "commit'lenmemiş\n")
        self.assertIn("?? kirli.txt", self.durum())
        self.assertEqual(self.g("remote"), "")
        self.assertIn("Push yapılmadı", cikti)
        self.assertIn("zaten", birlestir.metin(birlestir.sina(self.ayar, "main")))

    def test_cakisma_hicbir_sey_degismez(self) -> None:
        """İki dal aynı satırı değiştirmiş: sınama dosyayı söyler; uygula ret, ref / HEAD / dosya / etiket aynı."""
        self.gece_ac(1)
        self.commit("ortak.txt", "a\nGECE\nc\n", "gece değişikliği")
        self.g("switch", "-q", "main")
        self.commit("ortak.txt", "a\nANA\nc\n", "ana değişikliği")
        self.g("switch", "-q", GECE)
        once = self.resim()
        d = birlestir.sina(self.ayar)
        self.assertEqual(d.cakisma, ["ortak.txt"])
        self.assertFalse(d.hazir)
        with self.assertRaises(YhHata) as e:
            birlestir.uygula(self.ayar)
        self.assertIn("ortak.txt", str(e.exception))
        self.assertIn("Hiçbir şeye dokunulmadı", str(e.exception))
        self.assertEqual(self.resim(), once)
        self.assertEqual(self.g("tag"), "")
        self.assertFalse((self.kok / ".git" / "MERGE_HEAD").exists())

    def test_ana_dal_ilerlemis_cakismasiz(self) -> None:
        """Ana dal gece dalından sonra başka dosyada ilerlemiş: birleşme ikisini de taşır, iş ağacı güncel."""
        self.gece_ac(1)
        self.g("switch", "-q", "main")
        self.commit("ana.txt", "ana\n", "ana ilerledi")
        self.g("switch", "-q", GECE)
        birlestir.uygula(self.ayar)
        self.assertEqual(self.g("symbolic-ref", "--short", "HEAD"), "main")
        self.assertTrue((self.kok / "ana.txt").exists())
        self.assertTrue((self.kok / "madde0.txt").exists())
        self.assertEqual(self.durum(), "")

    def test_ana_daldayken_tek_gece_dali_bulunur(self) -> None:
        """Ana dal açık, tek birleşmemiş gece dalı: kendiliğinden seçilir; iş ağacı ileri alınır (ff-only)."""
        self.gece_ac(2)
        self.g("switch", "-q", "main")
        self.assertFalse((self.kok / "madde0.txt").exists())
        self.assertEqual(birlestir.birlesmemis(self.ayar), [GECE])
        birlestir.uygula(self.ayar)
        self.assertTrue((self.kok / "madde1.txt").exists())
        self.assertEqual(birlestir.birlesmemis(self.ayar), [])
        self.assertEqual(self.durum(), "")

    def test_adim_tutmazsa_geri_alinir(self) -> None:
        """Ana dal ileri alınamazsa etiket silinir, ana dal yerinde: depo eski hâli."""
        self.gece_ac(1)
        once = self.resim()
        asil = birlestir._g

        def bozuk(ayar, *a):  # type: ignore[no-untyped-def]
            return (1, "", "kilitli") if a[0] == "update-ref" else asil(ayar, *a)

        with mock.patch.object(birlestir, "_g", bozuk), self.assertRaises(YhHata) as e:
            birlestir.uygula(self.ayar)
        self.assertIn("geri alındı", str(e.exception))
        self.assertEqual(self.resim(), once)
        self.assertEqual(self.g("tag"), "")

    def test_kapali_nedenler(self) -> None:
        """Gece dalı yok, koşu canlı, birden çok gece dalı: kapalı ve nedeni Türkçe; hiçbir şey yazılmaz."""
        self.assertIn("gece dalı yok", birlestir.sina(self.ayar).neden)
        self.gece_ac(1)
        with mock.patch("yolharitasi.kos.baska_zincir", return_value="zincir gece sürücüsünde"):
            d = birlestir.sina(self.ayar)
            self.assertIn("koşu sürüyor", d.neden)
            with self.assertRaises(YhHata):
                birlestir.uygula(self.ayar)
        self.g("switch", "-q", "main")
        self.g("switch", "-q", "-c", "yh/gece-2026-11-30")
        self.commit("baska.txt", "x\n", "başka")
        self.g("switch", "-q", "main")
        self.assertIn("birden çok", birlestir.sina(self.ayar).neden)
        self.assertTrue(birlestir.sina(self.ayar, GECE).hazir)
        self.assertEqual(self.g("tag"), "")

    def test_etiket_adi_doluysa_ek_alir(self) -> None:
        self.gece_ac(1)
        self.g("tag", "yh/arsiv/gece-2026-11-29", "main")
        birlestir.uygula(self.ayar)
        self.assertEqual(self.g("rev-parse", "main^2"), self.g("rev-parse", "yh/arsiv/gece-2026-11-29-2^{commit}"))

    def test_cli(self) -> None:
        self.gece_ac(1)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(main(["--kok", str(self.kok), "birlestir"]), 0)
        self.assertIn("Hazır", cikti.getvalue())
        self.assertEqual(self.g("symbolic-ref", "--short", "HEAD"), GECE, "öneri dokunmaz")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), "birlestir", "uygula"]), 0)
        self.assertEqual(self.g("symbolic-ref", "--short", "HEAD"), "main")
