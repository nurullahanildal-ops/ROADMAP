"""MOT-HRT-34a (F-0026): koşu sonu panelinde dört düğme; kapalıysa nedeni düz Türkçe."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import haritaveri
from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")
ADLAR = ["commit", "birlestir", "push", "depo"]


class KosuDugmeleriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        (self.kok / "a.txt").write_text("a\n", encoding="utf-8", newline="\n")
        self.g("add", "a.txt")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> str:
        r = subprocess.run(["git", *a], cwd=self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def dugme(self, sayi: int = 0, canli: bool = False) -> dict[str, dict]:
        sonuc = haritaveri.kosu_dugmeleri(self.ayar, {"sayi": sayi}, canli)
        self.assertEqual([x["ad"] for x in sonuc], ADLAR)
        return {x["ad"]: x for x in sonuc}

    def test_temiz_depoda_dortu_kapali_nedenli(self) -> None:
        d = self.dugme()
        self.assertFalse(d["commit"]["acik"])
        self.assertIn("değişiklik yok", d["commit"]["neden"])
        self.assertFalse(d["birlestir"]["acik"])
        self.assertIn("Uzak depo yok", d["push"]["neden"])
        self.assertTrue(d["depo"]["acik"])
        for x in d.values():
            self.assertEqual(x["acik"], not x["neden"])

    def test_degisiklik_commit_acar(self) -> None:
        self.assertTrue(self.dugme(sayi=2)["commit"]["acik"])

    def test_surucu_canliyken_dortu_ret(self) -> None:
        with mock.patch("yolharitasi.kos.baska_zincir", return_value="canlı"):
            d = self.dugme(sayi=2, canli=True)
        for x in d.values():
            self.assertFalse(x["acik"])
            self.assertIn("Koşu sürüyor", x["neden"])

    def test_birlesmemis_gece_dalinda_push_kapali(self) -> None:
        self.g("remote", "add", "origin", str(self.kok / "yok"))
        self.g("switch", "-q", "-c", "yh/gece-2026-11-29")
        (self.kok / "b.txt").write_text("b\n", encoding="utf-8", newline="\n")
        self.g("add", "b.txt")
        self.g("commit", "-q", "-m", "gece")
        d = self.dugme()
        self.assertTrue(d["birlestir"]["acik"])
        self.assertIn("birleşmedi", d["push"]["neden"])
        self.assertFalse(d["depo"]["acik"])
        self.assertIn("zaten var", d["depo"]["neden"])

    def test_git_deposu_degilse_dortu_kapali(self) -> None:
        gecici_sil(self.kok / ".git")
        with mock.patch("yolharitasi.birlestir._g", return_value=(128, "", "")):
            d = self.dugme()
        self.assertTrue(all(not x["acik"] for x in d.values()))

    @unittest.skipUnless(NODE, "node yok")
    def test_kokpit_dugmeleri_cizer(self) -> None:
        veri = {"pano": {"kosu_sonu": {"sayi": 0, "satirlar": [], "dugmeler": [
            {"ad": "commit", "etiket": "Commit et", "acik": True, "neden": ""},
            {"ad": "push", "etiket": "Push et", "acik": False, "neden": "Uzak depo yok <b>"},
        ]}}}
        kod = f"const k=require({json.dumps(str(JS))});console.log(k.kokpitHtml({json.dumps(veri)}));"
        c = subprocess.run([NODE or "node", "-e", kod], capture_output=True, encoding="utf-8", timeout=60).stdout
        self.assertIn('data-islem="commit">Commit et', c)
        self.assertIn('data-islem="push" disabled>Push et', c)
        self.assertIn("Uzak depo yok &lt;b&gt;", c)


if __name__ == "__main__":
    unittest.main()
