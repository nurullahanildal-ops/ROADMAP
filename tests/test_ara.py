from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ara, islem, kos


class AraTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-ARA", "Ara", "BE")
        self.bir = islem.ekle(self.ayar, "BE-ARA", "Birinci iş")
        self.iki = islem.ekle(self.ayar, "BE-ARA", "İkinci iş")
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)

    def yol(self, kimlik: str) -> Path:
        return ara.ara_yolu(self.ayar, kimlik)

    def test_madde_basina_kayit_olusur(self) -> None:
        ara.yaz(self.ayar, self.kod(self.bir), "dosya yazıldı", "test yaz")
        ara.yaz(self.ayar, self.kod(self.iki), "başka iş")
        self.assertTrue(self.yol(self.bir).exists())
        self.assertTrue(self.yol(self.iki).exists())
        self.assertEqual(self.yol(self.bir).parent.name, "ara")
        self.assertIn("sırada: test yaz", self.yol(self.bir).read_text(encoding="utf-8"))

    def kod(self, kimlik: str) -> str:
        return str(self.harita().madde(kimlik).kod)

    def test_sirada_tek_ve_eskisi_kalir(self) -> None:
        ara.yaz(self.ayar, self.kod(self.bir), "bir", "A")
        ara.yaz(self.ayar, self.kod(self.bir), "iki")
        ara.yaz(self.ayar, self.kod(self.bir), "üç", "B")
        satirlar = ara.oku(self.ayar, self.bir)
        self.assertEqual([s for s in satirlar if s.startswith("sırada:")], ["sırada: B"])
        self.assertEqual(satirlar[-1], "sırada: B")

    def test_boyut_sinirli(self) -> None:
        for i in range(ara.SATIR_SINIRI + 10):
            ara.yaz(self.ayar, self.kod(self.bir), f"adım {i} " + "x" * 1000, "s")
        satirlar = ara.oku(self.ayar, self.bir)
        self.assertEqual(len(satirlar), ara.SATIR_SINIRI + 1)  # + sırada
        self.assertTrue(all(len(s) <= ara.SATIR_UZUNLUGU + 12 for s in satirlar))
        self.assertIn(f"adım {ara.SATIR_SINIRI + 9} ", satirlar[-2])

    def test_bitti_kaydi_siler(self) -> None:
        ara.yaz(self.ayar, self.kod(self.bir), "yapıldı")
        ara.yaz(self.ayar, self.kod(self.iki), "yapıldı")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        self.assertFalse(self.yol(self.bir).exists())
        self.assertTrue(self.yol(self.iki).exists())  # başka maddeye dokunulmaz

    def test_kaydet_tamam_siler(self) -> None:
        ara.yaz(self.ayar, self.kod(self.bir), "yapıldı")
        islem.bitti(self.ayar, self.bir, "test 1/1")
        ara.yaz(self.ayar, self.kod(self.bir), "kapanıştan sonra yazıldı")  # kayıt yeniden belirdi
        self.assertTrue(self.yol(self.bir).exists())
        self.assertTrue(kos.kaydet(self.ayar, self.bir).startswith("TAMAM"))
        self.assertFalse(self.yol(self.bir).exists())

    def test_kaydet_donunce_kaydi_tutar(self) -> None:
        ara.yaz(self.ayar, self.kod(self.iki), "yarım kaldı")
        self.assertFalse(kos.kaydet(self.ayar, self.iki).startswith("TAMAM"))
        self.assertTrue(self.yol(self.iki).exists())

    def test_bos_yapilan_reddedilir(self) -> None:
        with self.assertRaises(ValueError):
            ara.yaz(self.ayar, self.kod(self.bir), "   ")


if __name__ == "__main__":
    unittest.main()


class MekanikTesti(KasaTesti):
    def test_test_satiri_ve_dosya_modelsiz_yazilir(self) -> None:
        cikti = "...\nRan 12 tests in 0.5s\n\nOK\n"
        self.assertEqual(ara.son_test_satiri(cikti), "Ran 12 tests in 0.5s OK")
        self.assertEqual(ara.son_test_satiri("hiç yok"), "")
        ara.mekanik(self.ayar, "X-1", "X-1", ["a.py", "b.py"], "Ran 3 tests in 0.1s OK")
        ara.mekanik(self.ayar, "X-1", "X-1", ["a.py", "b.py"], "Ran 3 tests in 0.1s OK")  # tekrar: eklenmez
        satir = ara.oku(self.ayar, "X-1")
        self.assertEqual(len(satir), 1)
        self.assertIn("değişen: a.py, b.py", satir[0])
        self.assertIn("test: Ran 3 tests", satir[0])
        self.assertIsNone(ara.mekanik(self.ayar, "X-2", "X-2", []))

    def test_iz_dosyasindan_son_test(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as d:
            iz = Path(d) / "iz.jsonl"
            iz.write_text(
                json.dumps({"m": [{"text": "Ran 1 test in 0.1s\n\nFAILED (failures=1)"}]}) + "\n"
                + json.dumps({"m": "Ran 5 tests in 1.0s\n\nOK"}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(ara.son_test_izden(iz), "Ran 5 tests in 1.0s OK")


class PaketAraTesti(AraTesti):
    def test_paket_ara_kayit_ve_sozlesme(self) -> None:
        from yolharitasi.harita import Harita

        ara.ekle(self.ayar, self.bir, self.bir, "a.py yazıldı", "testi çalıştır")
        h = Harita.yukle(self.ayar)
        paket = kos.paket(self.ayar, h, h.madde(self.bir))
        self.assertIn("ara kayıt: - ", paket)
        self.assertIn("a.py yazıldı", paket)
        self.assertIn("sırada: testi çalıştır", paket)
        self.assertIn("yh ara <KOD>", kos.SOZLESME)
