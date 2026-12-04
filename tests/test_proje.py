"""Çok proje: `[[motor]]` ayarı ve `yh proje liste` (MOT-PRJ-1a)."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import cli, islem, proje
from yolharitasi.ayar import motorlar, yukle
from yolharitasi.hata import YhHata


class ProjeListeTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self._gecici / "yalniz claude").mkdir()
        (self._gecici / "yalniz claude" / "CLAUDE.md").write_text("# x\n", encoding="utf-8")

    def _motor_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin, encoding="utf-8", newline="\n")

    def _uc_motor(self) -> None:
        self._motor_ekle(
            '[[motor]]\nad = "Modelleyici"\nkok = "../modelleyici"\ntakma = ["model"]\n\n'
            f'[[motor]]\nad = "Yalın"\nkok = "{(self._gecici / "yalniz claude").as_posix()}"\n\n'
            '[[motor]]\nad = "Kayıp"\nkok = "../yok"\n'
        )

    def test_ayar_motor_listesi(self) -> None:
        self.assertEqual(motorlar(self.ayar), [])
        self._uc_motor()
        ms = motorlar(self.ayar)
        self.assertEqual([m.ad for m in ms], ["Modelleyici", "Yalın", "Kayıp"])
        self.assertEqual(ms[0].kok.resolve(), self.motor.resolve(), "göreli kök sürücü köküne göre")
        self.assertEqual(ms[0].takma, ("model",))
        self.assertTrue(ms[1].kok.is_absolute())

    def test_bozuk_motor_ayari_hata(self) -> None:
        self._motor_ekle('[[motor]]\nad = "Eksik"\n')
        with self.assertRaises(YhHata):
            motorlar(self.ayar)

    def test_ayni_ad_iki_kez_hata(self) -> None:
        self._motor_ekle('[[motor]]\nad = "A"\nkok = "x"\n\n[[motor]]\nad = "a"\nkok = "y"\n')
        with self.assertRaises(YhHata):
            motorlar(self.ayar)

    def test_liste_durumlari(self) -> None:
        self._uc_motor()
        islem.basla(yukle(self.motor), "be-ses-2")
        ds = {d["ad"]: d for d in proje.liste(self.ayar)}
        m = ds["Modelleyici"]
        self.assertTrue(m["kurulu"])
        self.assertEqual(m["yarim"], ["BE-SES-2"])
        self.assertEqual(m["imlec"], "BE-SES-2")
        self.assertGreater(m["toplam"], 0)
        self.assertIn("soru", m)
        self.assertFalse(ds["Yalın"]["kurulu"])
        self.assertIn("/yh-kur", ds["Yalın"]["hata"])
        self.assertEqual(ds["Kayıp"]["hata"], "klasör yok")
        self.assertFalse((self._gecici / "yalniz claude" / ".yolharitasi.toml").exists(), "kurulu olmayana yazılmaz")

    def test_liste_motora_yazmaz(self) -> None:
        self._uc_motor()
        once = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        proje.liste(self.ayar)
        sonra = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        self.assertEqual(once, sonra)

    def test_cli_metin_ve_json(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "liste"]), 0)
        self.assertIn("motor yok", cikti.getvalue())
        self._uc_motor()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "liste"]), 0)
        metin = cikti.getvalue()
        self.assertIn("Modelleyici (model) · %", metin)
        self.assertIn("açık soru", metin)
        self.assertIn("Yalın · yh kurulu değil", metin)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "--json"]), 0)
        veri = json.loads(cikti.getvalue())
        self.assertEqual([d["ad"] for d in veri], ["Modelleyici", "Yalın", "Kayıp"])


if __name__ == "__main__":
    unittest.main()
