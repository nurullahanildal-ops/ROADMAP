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
from yolharitasi import (
    bosluk,
    cli,
    git,
    guvenlik,
    kos,
    mimari,
    sorgu_paket,
    sorgu_tara,
    sorgu_yarim,
    taban,
    yapi,
    yarim,
    yarim_hepsi,
)
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita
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


class YarimKalanAdimlar(unittest.TestCase):
    """EKO-CKR-18: amaç, taban, mimari, yapı, güvenlik ve toplama da kod kökünü okur."""

    def setUp(self) -> None:
        YarimHatAyriKok.setUp(self)  # type: ignore[arg-type]
        (self.kod / "README.md").write_text("# Defter\n\nKişisel notları saklayan küçük uygulama.\n", encoding="utf-8")
        (self.kod / "package.json").write_text('{"scripts": {"test": "node t.js"}}\n', encoding="utf-8")
        _g(self.kod, "add", "-A")
        _g(self.kod, "commit", "-q", "-m", "readme")
        self.ayar = yukle(self.harita)

    def _kod_durumu(self) -> str:
        return _g(self.kod, "status", "--porcelain", "-uall", "--ignored")

    def _cli(self, *arg: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.harita), *arg]), 0)
        return cikti.getvalue()

    def test_amac_ve_mimari_kodun_readmesini_okur(self) -> None:
        self.assertIn("notları saklayan", self._cli("yarim", "amac"))
        self.assertIn("notları saklayan", mimari.amac(self.ayar)[0])

    def test_taban_komutu_ve_degisen_dosyalar_koddan(self) -> None:
        self.assertIn("test", taban.komutlar(self.ayar))
        sha = _g(self.kod, "rev-parse", "HEAD").strip()
        (self.kod / "uygulama.py").write_text("x = 3\n", encoding="utf-8")
        self.assertEqual(taban.degisen_dosyalar(self.ayar, {"sha": sha}), ["uygulama.py"])

    def test_yapi_guvenlik_bosluk_kodu_gorur_koda_yazmaz(self) -> None:
        once = self._kod_durumu()
        d = yapi.denetle(self.ayar)
        self.assertEqual(d.kod_sayisi, 1)
        self.assertNotIn("README yok", [b.baslik for b in d.bulgular])
        guvenlik.bulgular(self.ayar)
        bosluk.celiskiler(self.ayar, {})
        self.assertEqual(sorgu_yarim._yedek(self.ayar), "README.md")
        self.assertTrue(sorgu_yarim._gecerli(self.ayar, "README.md:1"))
        self.assertEqual(self._kod_durumu(), once)

    def test_toplama_envanteri_kod_deposundan(self) -> None:
        _g(self.kod, "branch", "yan-dal")
        once = self._kod_durumu()
        self.assertIn("yan-dal", self._cli("toplama-envanter"))
        self.assertEqual(self._kod_durumu(), once)

    def test_toplama_onayi_kod_deposunda_uygulanir(self) -> None:
        (self.kod / "package.json").write_text('{"scripts": {"test": "python -c 0"}}\n', encoding="utf-8")
        _g(self.kod, "commit", "-q", "-am", "test komutu")
        _g(self.kod, "branch", "yan-dal")
        self._cli("yarim", "agac", "--uygula")
        self._cli("yarim", "topla", "--uygula")
        self._cli("cevap", "ALT-YARIM-2", "öneri")
        self._cli("yarim", "topla", "--onay")
        self.assertNotIn("yan-dal", _g(self.kod, "branch"))
        self.assertIn("/dal/yan-dal", _g(self.kod, "tag"))
        self.assertEqual(_g(self.kod, "status", "--porcelain", "-uall"), "")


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


class SorguAyriKok(unittest.TestCase):
    """EKO-CKR-19: sorgu adımları kanıtı ve belgeleri kod kökünde de arar."""

    def setUp(self) -> None:
        UzakHaritaUcTanUca.setUp(self)  # type: ignore[arg-type]
        with contextlib.redirect_stdout(io.StringIO()):
            cli.main(["--kok", str(self.harita), "init"])
        self.ayar = yukle(self.harita)

    def test_kod_kanidi_dusmez(self) -> None:
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, "uygulama.py:1"))
        self.assertTrue(sorgu_paket.kanit_dosyasi_var(self.ayar, "uygulama.py"))
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, ".yolharitasi.toml:1"))
        b = {"mercek": "amac", "onem": "ORTA", "ozet": "x", "kanit": "uygulama.py:1"}
        self.assertEqual(sorgu_paket.suz(self.ayar, [b]), ([b], []))

    def test_gecersiz_kanit_duser(self) -> None:
        (self.kod.parent / "dis.py").write_text("x\n", encoding="utf-8")
        for kotu in ("uygulama.py:9", "yok.py:1", "../dis.py:1"):
            self.assertFalse(sorgu_paket.kanit_gecerli(self.ayar, kotu), kotu)

    def test_ayni_adli_dosyada_satir_kod_kokunde_aranir(self) -> None:
        (self.harita / "ortak.md").write_text("a\n", encoding="utf-8")
        (self.kod / "ortak.md").write_text("a\nb\n", encoding="utf-8")
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, "ortak.md:2"))

    def test_belgeler_kod_kokunden_taranir(self) -> None:
        (self.kod / "CLAUDE.md").write_text("`src/yok.py` ve `uygulama/yok.md`\n", encoding="utf-8")
        (self.kod / "docs").mkdir()
        (self.kod / "docs" / "TASARIM.md").write_text("- **Durum:** kod yok\n", encoding="utf-8")
        (self.kod / "adr").mkdir()
        (self.kod / "adr" / "adr-001.md").write_text("# Seçim\n", encoding="utf-8")
        h = Harita.yukle(self.ayar)
        for gecis in (sorgu_tara.gecis_c, sorgu_tara.gecis_j):
            bulgular = gecis(self.ayar, h, [])
            self.assertTrue(bulgular, gecis.__name__)
            self.assertTrue(all(sorgu_paket.kanit_gecerli(self.ayar, b["kanit"]) for b in bulgular))
        self.assertEqual([a["id"] for a in sorgu_tara.proje_kararlari(self.ayar)], ["adr/adr-001.md"])

    def test_paket_kod_kokunu_soyler(self) -> None:
        self.assertIn(self.kod.as_posix(), sorgu_paket.paket(self.ayar, Harita.yukle(self.ayar)))


if __name__ == "__main__":
    unittest.main()
