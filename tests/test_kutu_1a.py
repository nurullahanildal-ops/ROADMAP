"""MOT-KOS-97a: soru kutusu biçimi ve kaydı."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kutu
from yolharitasi.hata import YhHata

ALANLAR = {"kimlik", "proje", "kok", "ajan", "madde", "soru", "oneri", "secenekler", "serbest", "zaman", "durum"}


class KutuTest(unittest.TestCase):
    def setUp(self) -> None:
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        p = mock.patch.dict(os.environ, {"YH_EV": self._d.name})
        p.start()
        self.addCleanup(p.stop)
        self.kok = Path(self._d.name) / "proje"

    def _ekle(self, soru: str = "Hangisi?", **kw: object) -> dict:
        return kutu.ekle("p", self.kok, soru, ["A", "B"], "A", madde="X-1", ajan="işçi", **kw)  # type: ignore[arg-type]

    def test_tek_json_satiri_ve_alanlar(self) -> None:
        k = self._ekle()
        satirlar = kutu.dosya().read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(satirlar), 1)
        self.assertEqual(json.loads(satirlar[0]), k)
        self.assertTrue(set(k) >= ALANLAR)
        self.assertEqual(k["durum"], "bekliyor")
        self.assertEqual(k["secenekler"], ["A", "B"])
        self.assertTrue(k["serbest"])

    def test_kimlik_artar_ve_ayni_soru_tekrarlanmaz(self) -> None:
        a = self._ekle()
        self.assertEqual(self._ekle()["kimlik"], a["kimlik"])
        b = self._ekle("Başka?")
        self.assertNotEqual(a["kimlik"], b["kimlik"])
        self.assertEqual(len(kutu.oku()), 2)

    def test_gecersiz_soru_reddedilir(self) -> None:
        for soru, sik, oneri in [("", ["A", "B"], "A"), ("s", ["A"], "A"), ("s", ["A", "A"], "A"), ("s", ["A", "B"], "C")]:
            with self.assertRaises(YhHata):
                kutu.ekle("p", self.kok, soru, sik, oneri)
        self.assertEqual(kutu.oku(), [])

    def test_kapat_ve_bekleyenler(self) -> None:
        k = self._ekle()
        self.assertEqual(len(kutu.bekleyenler()), 1)
        kapali = kutu.kapat(k["kimlik"], "A")
        self.assertEqual((kapali["durum"], kapali["cevap"]), ("kapandi", "A"))
        self.assertEqual(kutu.bekleyenler(), [])
        with self.assertRaises(YhHata):
            kutu.kapat(k["kimlik"])
        with self.assertRaises(YhHata):
            kutu.kapat("Q-9999")

    def test_kapali_soru_yeniden_sorulabilir(self) -> None:
        k = self._ekle()
        kutu.kapat(k["kimlik"], "B")
        self.assertNotEqual(self._ekle()["kimlik"], k["kimlik"])

    def test_bozuk_satir_atlanir(self) -> None:
        self._ekle()
        with open(kutu.dosya(), "a", encoding="utf-8") as f:
            f.write("{bozuk\n")
        self.assertEqual(len(kutu.oku()), 1)
        self._ekle("Yeni?")
        self.assertEqual(len(kutu.oku()), 2)

    def test_iki_proje_ayni_kutuda(self) -> None:
        kutu.ekle("a", self.kok / "a", "S?", ["A", "B"], "B")
        kutu.ekle("b", self.kok / "b", "S?", ["A", "B"], "B")
        self.assertEqual({k["proje"] for k in kutu.bekleyenler()}, {"a", "b"})


if __name__ == "__main__":
    unittest.main()
