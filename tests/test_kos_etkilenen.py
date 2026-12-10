"""MOT-KOS-138a: zincirleme test seçici (dolaylı bağ + her zaman koşan testler)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import kos

TARIF = '\n[tarif]\ntest = "py -3.12 -m unittest discover -s tests -t ."\nlint = "uvx ruff check ."\n'


class ZincirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + TARIF, encoding="utf-8", newline="\n")
        m = self.kok / "motor" / "yolharitasi"
        m.mkdir(parents=True)
        (m / "alt.py").write_text("X = 1\n", encoding="utf-8")
        (m / "orta.py").write_text("from .alt import X\n", encoding="utf-8")
        (m / "ust.py").write_text("from .orta import X\n", encoding="utf-8")
        (m / "uzak.py").write_text("from .ust import X\n", encoding="utf-8")
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (d / "test_orta.py").write_text("from yolharitasi import orta\n", encoding="utf-8")
        (d / "test_ust.py").write_text("from yolharitasi import ust\n", encoding="utf-8")
        (d / "test_uzak.py").write_text("from yolharitasi import uzak\n", encoding="utf-8")
        (d / "test_altsurec_kodlama.py").write_text("import unittest\n", encoding="utf-8")

    def test_dolayli_kullanan_test_secilir(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/alt.py"])
        self.assertIn("tests/test_orta.py", sonuc)
        self.assertIn("tests/test_ust.py", sonuc)

    def test_derinlik_siniri(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/alt.py"])
        self.assertNotIn("tests/test_uzak.py", sonuc)
        sonuc3 = kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/alt.py"], derinlik=3)
        self.assertIn("tests/test_uzak.py", sonuc3)

    def test_derinlik_sifir_yalniz_dogrudan(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/alt.py"], derinlik=0)
        self.assertEqual(sonuc, ["tests/test_altsurec_kodlama.py"])

    def test_her_zaman_testi_py_degisince_eklenir(self) -> None:
        self.assertIn("tests/test_altsurec_kodlama.py", kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/alt.py"]))
        self.assertNotIn("tests/test_altsurec_kodlama.py", kos.etkilenen_testler(self.ayar, ["docs/a.md"]))
