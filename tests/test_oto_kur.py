from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli, kanca, oto_kur


class OtoKurTespitTesti(unittest.TestCase):
    def test_yeni_bos_proje_tespit_ve_otomatik_kur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t) / "yeni-app"
            kok.mkdir()

            d = oto_kur.tespit(kok)
            self.assertFalse(d["yh_kurulu"])
            self.assertFalse(d["harita_var"])
            self.assertFalse(d["plan_var"])
            self.assertEqual(d["proje_turu"], "yeni")
            self.assertEqual(d["durum"], "kurulu_degil_yeni")
            self.assertEqual(d["akis"], "yeni_proje_kur")
            self.assertEqual(len(d["sorular"]), 3)

            onizleme = oto_kur.otomatik_kur(kok, amac="Hızlı fatura takip aracı", onay=False)
            self.assertFalse(onizleme["uygulandi"])
            self.assertFalse((kok / ".yolharitasi.toml").exists(), "onaysız dosya yazılmaz")

            sonuc = oto_kur.otomatik_kur(kok, amac="Hızlı fatura takip aracı", onay=True)
            self.assertTrue(sonuc["uygulandi"])
            self.assertTrue((kok / ".yolharitasi.toml").is_file())
            self.assertIn("Hızlı fatura takip aracı", (kok / ".yolharitasi.toml").read_text(encoding="utf-8"))
            self.assertTrue((kok / "yol-haritasi" / "_durum" / "harita.json").is_file())
            sonra = sonuc["tespit_sonra"]
            self.assertTrue(sonra["yh_kurulu"])
            self.assertTrue(sonra["harita_var"])
            self.assertTrue(sonra["amac_var"])
            self.assertGreater(sonra["sayilar"]["toplam"], 0, "hat kur başlangıç plan maddeleri açıldı")

    def test_yarim_proje_tespit_amac_adayi_ve_otomatik_kur(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t) / "yarim-app"
            kok.mkdir()
            (kok / "README.md").write_text("# Yarım App\n\nSesle çalışan yerel ev kontrol asistanı.\n", encoding="utf-8")
            (kok / "main.py").write_text("print('merhaba')\n", encoding="utf-8")

            d = oto_kur.tespit(kok)
            self.assertFalse(d["yh_kurulu"])
            self.assertEqual(d["proje_turu"], "yarim")
            self.assertEqual(d["durum"], "kurulu_degil_yarim")
            self.assertEqual(d["akis"], "yarim_proje_kur")
            self.assertEqual(d["kod_sayisi"], 1)
            self.assertIn("Sesle çalışan yerel ev kontrol asistanı", d["amac_aday"])
            self.assertEqual(len(d["sorular"]), 4)

            sonuc = oto_kur.otomatik_kur(kok, amac="Yerel sesli ev otomasyonu", onay=True)
            self.assertTrue(sonuc["uygulandi"])
            self.assertIn("yh yarim --hepsi", sonuc["sonraki"])
            self.assertTrue((kok / ".yolharitasi.toml").is_file())
            self.assertTrue((kok / "yol-haritasi" / "_durum" / "harita.json").is_file())
            self.assertEqual(sonuc["tespit_sonra"]["amac"], "Yerel sesli ev otomasyonu")

    def test_cli_kur_tespit_ve_otomatik_json(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            kok = Path(t) / "cli-proj"
            kok.mkdir()
            (kok / "app.ts").write_text("export const x = 1;\n", encoding="utf-8")

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["kur", str(kok), "--tespit", "--json"])
            self.assertEqual(rc, 0)
            veri = json.loads(out.getvalue())
            self.assertEqual(veri["durum"], "kurulu_degil_yarim")
            self.assertEqual(veri["akis"], "yarim_proje_kur")

            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc2 = cli.main(["kur", str(kok), "--otomatik", "--amac", "Web arayüz motoru", "--json"])
            self.assertEqual(rc2, 0)
            oniz = json.loads(out2.getvalue())
            self.assertFalse(oniz["uygulandi"])
            self.assertFalse((kok / ".yolharitasi.toml").exists())

    def test_kanca_yarim_projeyi_her_acilista_tespit_eder(self) -> None:
        with tempfile.TemporaryDirectory() as ev, tempfile.TemporaryDirectory() as t:
            kok = Path(t) / "yarim-kanca"
            kok.mkdir()
            (kok / "index.py").write_text("x = 1\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev}):
                os.environ.pop("YH_KOS_SURUCU", None)
                c1 = kanca.baslangic({"cwd": str(kok), "source": "startup"})
                c2 = kanca.baslangic({"cwd": str(kok), "source": "startup"})
            self.assertIsNotNone(c1)
            self.assertIsNotNone(c2, "kod içeren yarım projede yh kurulana kadar tespit sürer")
            ctx = c1["hookSpecificOutput"]["additionalContext"]  # type: ignore[index]
            self.assertIn("kurulu_degil_yarim", ctx)
            self.assertIn("yh kur --kesif --yarim", ctx)

    def test_sarici_klasor_ve_coklu_proje_tespiti(self) -> None:
        from yolharitasi.ayar import kok_bul

        with tempfile.TemporaryDirectory() as t:
            kok = Path(t)
            sarici = kok / "00-YOL-HARITASI"
            repo = sarici / "ROADMAP"
            repo.mkdir(parents=True)
            (sarici / "devam-notlari").mkdir()
            oto_kur.otomatik_kur(repo, amac="Ana yol haritası motoru", onay=True)

            self.assertEqual(kok_bul(sarici), repo.resolve())
            d = oto_kur.tespit(sarici)
            self.assertTrue(d["yh_kurulu"])
            self.assertTrue(d["harita_var"])
            self.assertTrue(d["amac_var"])
            self.assertEqual(Path(d["ayar_kok"]).resolve(), repo.resolve())

            # Çok projeli üst klasör yanlışlıkla tek bir çocuğa bağlanmamalı
            sirket = kok / "VAREZ-SIRKET"
            for ad in ("proje-a", "proje-b"):
                (sirket / ad).mkdir(parents=True)
                (sirket / ad / ".yolharitasi.toml").write_text(f'bicim = 1\n[proje]\nad = "{ad}"\n', encoding="utf-8")
            d2 = oto_kur.tespit(sirket)
            self.assertFalse(d2["yh_kurulu"])


if __name__ == "__main__":
    unittest.main()
