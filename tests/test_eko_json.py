"""EKO-KPT-8a: `yh eko veri --json` tek sürümlü kokpit veri ucu."""

import contextlib
import io
import json
import subprocess
import unittest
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

    def test_bilinmeyen_bolum_hata(self):
        with contextlib.redirect_stderr(io.StringIO()):
            kod, _ = self.calistir("yok")
        self.assertNotEqual(kod, 0)


if __name__ == "__main__":
    unittest.main()
