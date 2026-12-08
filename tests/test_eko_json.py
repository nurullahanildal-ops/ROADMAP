"""EKO-KPT-8a: `yh eko veri --json` tek sürümlü kokpit veri ucu."""

import contextlib
import io
import json
import sqlite3
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri

BOLUMLER = ("proje", "makine", "grafik", "dosya", "cikti", "git")


class TestOlcum(unittest.TestCase):

    def test_gpu_satiri_cozulur_na_none(self):
        r = subprocess.CompletedProcess([], 0, "RTX X, 12, [N/A], 8192\n", "")
        with patch("yolharitasi.haritaveri.subprocess.run", return_value=r):
            self.assertEqual(haritaveri._gpu(), [{"ad": "RTX X", "yuzde": 12, "kullanilan_mb": None, "toplam_mb": 8192}])

    def test_gpu_araci_yoksa_bos(self):
        with patch("yolharitasi.haritaveri.subprocess.run", side_effect=FileNotFoundError):
            self.assertEqual(haritaveri._gpu(), [])

    def test_cpu_sayaci_okunamazsa_none(self):
        with patch("yolharitasi.haritaveri._cpu_sayac", return_value=None), patch.object(haritaveri, "CPU_ORNEK_SN", 0):
            self.assertIsNone(haritaveri._cpu_yuzde())

    def test_cpu_yuzdesi(self):
        with patch("yolharitasi.haritaveri._cpu_sayac", side_effect=[(0, 0), (25, 100)]), \
                patch.object(haritaveri, "CPU_ORNEK_SN", 0):
            self.assertEqual(haritaveri._cpu_yuzde(), 75)

    def test_ram_bu_makinede_tutarli(self):
        ram = haritaveri._ram()
        if ram is not None:
            self.assertTrue(0 <= ram["kullanilan_mb"] <= ram["toplam_mb"])


class TestEkoVeri(KasaTesti):

    def calistir(self, *argv):
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "veri", *argv, "--json"])
        return kod, cikti.getvalue()

    def test_butun_bolumler_tek_surum(self):
        with patch("yolharitasi.haritaveri.olcum_al", return_value={"cpu_yuzde": 1, "ram": None, "gpu": []}):
            kod, metin = self.calistir()
        self.assertEqual(kod, 0)
        v = json.loads(metin)
        self.assertEqual(v["sema"], haritaveri.EKO_SEMA)
        for ad in BOLUMLER:
            self.assertIn(ad, v)
        self.assertEqual(v["makine"]["bu"]["olcum"]["cpu_yuzde"], 1)
        kimlikler = {d["id"] for d in v["grafik"]["dugumler"]}
        for k in v["grafik"]["kenarlar"]:
            self.assertIn(k["kaynak"], kimlikler)
            self.assertIn(k["hedef"], kimlikler)

    def test_tek_bolum(self):
        kod, metin = self.calistir("git")
        self.assertEqual(kod, 0)
        self.assertEqual(set(json.loads(metin)), {"sema", "uretildi", "git"})

    def cikti_bolumu(self, katalog=None):
        if katalog is not None:
            with open(self.kok / ".yolharitasi.toml", "a", encoding="utf-8") as f:
                f.write(f"\n[baglayicilar]\nkatalog = '{katalog}'\n")
        kod, metin = self.calistir("cikti")
        self.assertEqual(kod, 0)
        return json.loads(metin)["cikti"]

    def test_cikti_katalog_ayari_yoksa_yalniz_kosu(self):
        v = self.cikti_bolumu()
        self.assertIsNone(v["katalog"])
        self.assertEqual({d["kaynak"] for d in v["liste"]} - {"kosu"}, set())

    def test_cikti_katalogdan_ajanli_dosyalar(self):
        veri = self.kok / "veri"
        (veri / "99-sistem").mkdir(parents=True)
        (veri / "is").mkdir()
        (veri / "is" / "a.stl").write_bytes(b"x")
        db = veri / "99-sistem" / "katalog.db"
        with contextlib.closing(sqlite3.connect(db)) as bag:
            bag.execute("CREATE TABLE dosya (yol, boyut, proje, ajan, tur, tarih, katman)")
            bag.executemany("INSERT INTO dosya VALUES (?, 1, 'p', ?, 'model', ?, ?)", [
                ("is/a.stl", "modelleme", "2026-01-02", "cikti"),
                ("is/silik.blend", "modelleme", "2026-01-01", "is"),
                ("is/gecici.jpg", "atolye", "2026-01-03", "gecici"),
                ("is/ajansiz.md", "", "2026-01-03", "is"),
                ("../disari.md", "x", "2026-01-03", "is"),
            ])
            bag.commit()
        v = self.cikti_bolumu(db)
        self.assertEqual(v["katalog"], "okundu")
        katalog = [d for d in v["liste"] if d["kaynak"] == "katalog"]
        self.assertEqual([(d["ad"], d["var"]) for d in katalog], [("is/a.stl", True), ("is/silik.blend", False)])
        self.assertEqual(katalog[0]["ajan"], "modelleme")
        self.assertEqual(Path(katalog[0]["tam"]), (veri / "is" / "a.stl").resolve())

    def test_cikti_katalog_yok_ya_da_bozuk(self):
        bozuk = self.kok / "bozuk.db"
        bozuk.write_text("veritabanı değil " * 20, encoding="utf-8")
        self.assertEqual(self.cikti_bolumu(bozuk)["katalog"], "okunamadı")
        bozuk.unlink()
        kod, metin = self.calistir("cikti")
        self.assertEqual((kod, json.loads(metin)["cikti"]["katalog"]), (0, "yok"))

    def test_bilinmeyen_bolum_hata(self):
        with contextlib.redirect_stderr(io.StringIO()):
            kod, _ = self.calistir("yok")
        self.assertNotEqual(kod, 0)


if __name__ == "__main__":
    unittest.main()
