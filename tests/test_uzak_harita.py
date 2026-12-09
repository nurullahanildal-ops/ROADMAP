"""EKO-CKR-6d: uçtan uca — harita kökü kod kökünden ayrı; `yh init` ve commit haritaya, kod deposuna yh dosyası girmez."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import ayar as ayar_modulu
from yolharitasi import cli, git, kos, yarim, yarim_hepsi
from yolharitasi.ayar import yukle
from yolharitasi.hata import YhHata


def _g(dizin: Path, *a: str) -> str:
    r = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
        cwd=dizin,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return r.stdout


class _M:
    id = "T-1"
    kod = "T-1"
    baslik = "iş"

    def deger(self, _ad: str) -> None:
        return None


class UzakHaritaUcTanUca(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        ana = Path(t.name).resolve()
        self.harita, self.kod = ana / "harita", ana / "kod"
        self.harita.mkdir()
        self.kod.mkdir()
        (self.harita / ".yolharitasi.toml").write_text(
            '[proje]\nad = "t"\nkod = "T"\nkod_dizini = "../kod"\n[commit]\noto = true\n', encoding="utf-8"
        )
        (self.kod / "uygulama.py").write_text("x = 1\n", encoding="utf-8")
        _g(self.kod, "init", "-q")
        _g(self.kod, "add", "-A")
        _g(self.kod, "commit", "-q", "-m", "ilk")

    def test_init_haritaya_yazar_koda_dokunmaz(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = cli.main(["--kok", str(self.harita), "init"])
        self.assertEqual(rc, 0)
        self.assertTrue((self.harita / "yol-haritasi").is_dir())
        self.assertEqual(sorted(p.name for p in self.kod.iterdir() if p.name != ".git"), ["uygulama.py"])
        self.assertEqual(_g(self.kod, "status", "--porcelain"), "")

    def test_harita_kendi_deposuna_commit(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            cli.main(["--kok", str(self.harita), "init"])
        _g(self.harita, "init", "-q")
        _g(self.harita, "config", "user.name", "t")
        _g(self.harita, "config", "user.email", "t@t")
        _g(self.harita, "add", "-A")
        _g(self.harita, "commit", "-q", "-m", "ilk")
        (self.harita / "yol-haritasi" / "Roadmap.md").write_text("degisti\n", encoding="utf-8")
        (self.kod / "uygulama.py").write_text("x = 2\n", encoding="utf-8")
        ayar = yukle(self.harita)
        self.assertTrue(git.ayri_depo(self.harita, self.kod))
        self.assertEqual(ayar.kod_kok, self.kod)
        self.assertTrue(kos.harita_commit(ayar, _M(), "yh gece"))  # type: ignore[arg-type]
        self.assertNotIn("Roadmap.md", _g(self.harita, "status", "--porcelain"))
        self.assertEqual(_g(self.kod, "status", "--porcelain").split(), ["M", "uygulama.py"])


class YarimHatAyriKok(unittest.TestCase):
    """EKO-CKR-16: yarım hat git'i, defteri ve kodu kod kökünde arar."""

    def setUp(self) -> None:
        UzakHaritaUcTanUca.setUp(self)  # type: ignore[arg-type]
        with contextlib.redirect_stdout(io.StringIO()):
            cli.main(["--kok", str(self.harita), "init"])

    def test_taslak_kodu_gorur_koda_yazmaz(self) -> None:
        def yaz(ad: str, *satirlar: str) -> None:
            (self.kod / ad).write_text("".join(f"{s}\n" for s in satirlar), encoding="utf-8")

        yaz("STATE.md", "## Sıradaki adım", "", "- giriş ekranını bitir")
        yaz("LICENSE", "MIT License")
        _g(self.kod, "add", "-A")
        _g(self.kod, "commit", "-q", "-m", "defter")
        _g(self.kod, "checkout", "-q", "-b", "deneme")
        yaz("yeni.py", "y = 1")
        _g(self.kod, "add", "-A")
        _g(self.kod, "commit", "-q", "-m", "dalda")
        _g(self.kod, "checkout", "-q", "-")
        yaz("uygulama.py", "x = 2  # TODO: sınır koy")
        once = _g(self.kod, "status", "--porcelain", "-uall", "--ignored")
        t = yarim.taslak(yukle(self.harita))
        anahtarlar = [y.anahtar for d in t.dallar for y in d.yapraklar]
        for bek in ("yarim:kaldik:STATE.md", "yarim:biten:.", "yarim:degisen:.", "yarim:gitdal:deneme"):
            self.assertIn(bek, anahtarlar)
        self.assertTrue(any(a.startswith("yarim:todo:uygulama.py") for a in anahtarlar))
        self.assertIn("dil", [k.konu for k in t.kararlar])
        self.assertIn("lisans", [k.konu for k in t.kararlar])
        self.assertEqual(_g(self.kod, "status", "--porcelain", "-uall", "--ignored"), once)

    def test_hepsi_kesfi_kod_kokunde_kosar(self) -> None:
        gorulen: list[list[str]] = []

        def calistir(arg: list[str]) -> int:
            gorulen.append(arg)
            return 1

        yarim_hepsi.yurut(yukle(self.harita), calistir, "hizli")
        self.assertEqual(gorulen[0], ["kur", "--kesif", "--yarim", str(self.kod)])


class HafifKimlik(unittest.TestCase):
    """EKO-CKR-15: proje klasöründeki hafif kimlik, yh deposundaki harita köküne yönlendirir."""

    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        ana = Path(t.name).resolve()
        self.depo, self.proje = ana / "depo", ana / "proje"
        self.harita = self.depo / "projeler" / "t"
        self.harita.mkdir(parents=True)
        (self.proje / "alt").mkdir(parents=True)
        (self.harita / ".yolharitasi.toml").write_text(
            '[proje]\nad = "t"\nkod = "T"\nkod_dizini = "../../../proje"\n', encoding="utf-8"
        )
        self._kimlik("projeler/t")
        yama = mock.patch.object(ayar_modulu, "DEPO_KOKU", self.depo)
        yama.start()
        self.addCleanup(yama.stop)
        ortam = mock.patch.dict(os.environ)
        ortam.start()
        self.addCleanup(ortam.stop)
        os.environ.pop("YH_KOK", None)
        os.environ.pop("YH_SALT_OKUMA", None)

    def _kimlik(self, harita: str) -> None:
        (self.proje / ".yolharitasi.toml").write_text(
            f'[proje]\nad = "t"\nkod = "T"\n[baglanti]\nharita = "{harita}"\n', encoding="utf-8"
        )

    def test_kok_verilince_haritaya_gider(self) -> None:
        ayar = yukle(self.proje)
        self.assertEqual(ayar.kok, self.harita)
        self.assertEqual(ayar.kod_kok, self.proje)
        self.assertFalse(ayar.salt_okuma)

    def test_proje_alt_klasorunden_bayraksiz(self) -> None:
        with contextlib.chdir(self.proje / "alt"):
            ayar = yukle()
        self.assertEqual(ayar.kok, self.harita)
        self.assertFalse(ayar.salt_okuma)

    def test_yh_kok_harita_iken_projeden_yazilir(self) -> None:
        os.environ["YH_KOK"] = str(self.harita)
        with contextlib.chdir(self.proje):
            self.assertFalse(yukle().salt_okuma)

    def test_depo_disi_yol_reddedilir(self) -> None:
        for kotu in ("../proje", self.harita.as_posix() + "/../../../proje", "", "."):
            self._kimlik(kotu)
            with self.assertRaisesRegex(YhHata, "yh deposunun içinde"):
                yukle(self.proje)

    def test_harita_yoksa_acik_hata(self) -> None:
        self._kimlik("projeler/yok")
        with self.assertRaisesRegex(YhHata, "bağlı harita yok"):
            yukle(self.proje)

    def test_zincir_reddedilir(self) -> None:
        (self.harita / ".yolharitasi.toml").write_text('[baglanti]\nharita = "projeler/t"\n', encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "da hafif kimlik"):
            yukle(self.proje)


if __name__ == "__main__":
    unittest.main()
