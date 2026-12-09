"""EKO-CKR-5a: Windows yol davranışı (boşluklu, Türkçe karakterli, sürücü harfli, ters eğik çizgili yollar)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path, PureWindowsPath

from yolharitasi.eko import kapi, katalog
from yolharitasi.hata import YhHata

MAKINE_TOML = 'bicim = 1\n[[makine]]\nad = "m1"\nyetenekler = ["test"]\n'


class KatalogYolTestleri(unittest.TestCase):
    def test_bosluklu_turkce_dizinden_okur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            dizin = Path(t) / "Proje Dizini ığüşöç" / "makineler"
            dizin.mkdir(parents=True)
            (dizin / "m1.toml").write_text(MAKINE_TOML, encoding="utf-8", newline="\n")
            kat = katalog.yukle(dizin)
            self.assertEqual(kat.hatalar, ())
            self.assertEqual([m.ad for m in kat.makineler], ["m1"])

    def test_crlf_toml_okunur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "m1.toml").write_bytes(MAKINE_TOML.replace("\n", "\r\n").encode("utf-8"))
            self.assertEqual([m.ad for m in katalog.yukle(Path(t)).makineler], ["m1"])

    def test_dizin_yoksa_bos(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kat = katalog.yukle(Path(t) / "yok klasör")
            self.assertEqual((kat.makineler, kat.hatalar), ((), ()))


class UzakYolTestleri(unittest.TestCase):
    def test_surucu_harfi_ve_ters_cizgi_ayrimi(self) -> None:
        p = PureWindowsPath(r"C:\Projeler\yol haritası")
        self.assertEqual(p.drive, "C:")
        self.assertEqual(p.as_posix(), "C:/Projeler/yol haritası")

    def test_guvenli_argumanlar(self) -> None:
        kapi.uzak_arguman_dogrula(("ls-remote", "origin", "refs/heads/main", "C:/Projeler/x"))

    def test_tehlikeli_argumanlar_reddedilir(self) -> None:
        for kotu in ("a b", 'a"b', "a;b", r"a\b", "a&b", "$(x)", "ığ"):
            with self.subTest(kotu=kotu), self.assertRaises(YhHata):
                kapi.uzak_arguman_dogrula((kotu,))

    def test_klon_yolunda_tirnak_reddedilir(self) -> None:
        with self.assertRaises(YhHata):
            kapi.ssh_git("laptop", r'C:\Projeler\"x')

    def test_klon_yolu_bosluklu_kabul_edilir(self) -> None:
        # Kurulum aşamasında hata vermemeli; komut çalıştırılana dek ağa çıkılmaz.
        self.assertTrue(callable(kapi.ssh_git("laptop", r"C:\Proje ler\yol haritası")))

    def test_gecersiz_hedef(self) -> None:
        for h in ("", "-oProxyCommand=x", "a b"):
            with self.subTest(h=h), self.assertRaises(YhHata):
                kapi.ssh_git(h, "C:/x")


if __name__ == "__main__":
    unittest.main()
