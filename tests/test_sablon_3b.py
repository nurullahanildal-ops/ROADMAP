"""3B / donanım şablonu (MOT-BAS-15): kurulum klasörden şablon seçer, `src` dalı yazılım kategorisine (UI) düşmez.

İkinci projenin (quest3_kask) biçimi: `src/` altında çoğu Blender / trimesh betiği, birkaç `.scad`; model dosyaları başka
klasörde. Şablon kuralı (`[ice_kategori]`) yalnız projede tablo yoksa geçer.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kesif, kurulum, yarim
from yolharitasi.ayar import Kategori, yukle
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.ice import kategori_bul
from yolharitasi.katman import sablon_oner

BPY = "import bpy\nimport bmesh\n\nX = 1\n"
TRIMESH = "from trimesh import load\n\nY = 2\n"
DUZ = "def topla(a, b):\n    return a + b\n"


class SablonTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = Path(tempfile.mkdtemp(prefix="yh-3b-"))
        self.kok = self._gecici / "kask"
        ev = self._gecici / "ev"
        yama = mock.patch.dict(
            os.environ, {"USERPROFILE": str(ev), "HOME": str(ev), "CLAUDE_CODE_SESSION_ID": "", "YH_KOS_SURUCU": ""}
        )
        yama.start()
        self.addCleanup(yama.stop)

    def tearDown(self) -> None:
        shutil.rmtree(self._gecici, ignore_errors=True)

    def yaz(self, goreli: str, metin: str = DUZ) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def uc_b_projesi(self) -> None:
        for i in range(4):
            self.yaz(f"src/ironman/im_k3{i}.py", BPY)
        self.yaz("src/k17/olcu.py", TRIMESH)
        self.yaz("src/ortak.py", DUZ)
        self.yaz("src/ortak2.py", DUZ)
        self.yaz("src/plaka.scad", "cube(10);\n")
        self.yaz("STATE.md", "# kask\n\n## Amaç\n- Quest taşıyan kask.\n")

    def test_oneri(self) -> None:
        self.kok.mkdir(parents=True)
        self.assertEqual(sablon_oner(self.kok)[0], "yazilim", "boş klasör yazılım")
        self.uc_b_projesi()
        sab, neden = sablon_oner(self.kok)
        self.assertEqual(sab, "donanim-3b")
        self.assertIn("1 model dosyası", neden)
        self.assertIn("5/7 kod dosyası", neden)

    def test_yazilimda_birkac_model_dosyasi_3b_yapmaz(self) -> None:
        for i in range(6):
            self.yaz(f"src/m{i}.py")
        self.yaz("assets/logo.stl", "solid x\n")
        self.yaz("assets/kutu.obj", "v 0 0 0\n")
        self.yaz("tools/onizle.py", BPY)
        self.assertEqual(sablon_oner(self.kok)[0], "yazilim", "puan 3 ama öbür 6 kod dosyasından az")

    def test_init_sablonu_secer_ve_src_betik_dali(self) -> None:
        self.uc_b_projesi()
        kurulum.init(self.kok)
        a = yukle(self.kok)
        self.assertEqual(a.sablon, "donanim-3b")
        self.assertEqual([k.kod for k in a.kategoriler], ["MOD", "URE", "ELK", "BET", "OLC", "GUV", "BEL", "YON"])
        self.assertTrue((a.harita / "kategoriler" / "Model ve geometri.md").is_file())
        self.assertIn("çakışma testi", (a.harita / "Bitti tanımı.md").read_text(encoding="utf-8"))
        t = yarim.taslak(a)
        src = next(d for d in t.dallar if d.yol == "src")
        self.assertEqual(src.kategori, "BET")
        self.assertTrue(src.kod.startswith("BET-"), src.kod)
        self.assertFalse(any(d.kod.startswith(("UI-", "BE-")) for d in t.dallar), [d.kod for d in t.dallar])
        yarim.uygula(a, t)
        self.assertEqual([b.mesaj for b in dogrula(yukle(self.kok)) if b.seviye == "hata"], [])

    def test_kurallar_ve_varsayilan(self) -> None:
        self.uc_b_projesi()
        kurulum.init(self.kok)
        a = yukle(self.kok)
        self.assertEqual(kategori_bul(a, "src src"), "BET")
        self.assertEqual(kategori_bul(a, "Modeller model"), "MOD")
        self.assertEqual(kategori_bul(a, "Baskı ayarı"), "URE", "Türkçe harf sadeleşir")
        self.assertEqual(kategori_bul(a, "Ölçüm"), "OLC")
        self.assertEqual(kategori_bul(a, "kask kask"), "BET", "eşleşmeyen şablon varsayılanına (ilk kategori MOD değil)")
        self.assertEqual(kategori_bul(a, "kask", "GUV"), "GUV", "çağıranın varsayılanı önce")
        self.assertEqual(kategori_bul(a, "upcad"), "BET", "kök sözcük başında eşleşir, içinde değil")

    def test_yazilim_sablonu_src_cekirdege(self) -> None:
        self.yaz("src/ana.py")
        self.yaz("web/ekran.ts", "export const a = 1;\n")
        self.yaz("tests/test_ana.py")
        kurulum.init(self.kok)
        a = yukle(self.kok)
        self.assertEqual(a.sablon, "yazilim")
        kodlar = {d.yol: d.kategori for d in yarim.taslak(a).dallar}
        self.assertEqual((kodlar["src"], kodlar["web"], kodlar["tests"]), ("BE", "UI", "TST"))
        self.assertEqual(kategori_bul(a, "bilinmeyen"), "BE", "UI değil")

    def test_proje_tablosu_ve_kategorisi_sablonu_ezer(self) -> None:
        self.uc_b_projesi()
        kurulum.init(self.kok)
        a = yukle(self.kok)
        a.ham["ice_kategori"] = {"OLC": ["src"]}
        self.assertEqual(kategori_bul(a, "src"), "OLC")
        self.assertEqual(kategori_bul(a, "model"), "MOD", "proje tablosu varken şablon kuralı yok; varsayılan ilk kategori")
        a.ham.pop("ice_kategori")
        a.kategoriler = [Kategori("MOT", "Motor"), Kategori("EKL", "Eklenti")]
        self.assertEqual(kategori_bul(a, "src"), "MOT", "şablon varsayılanı (BET) projede yok: ilk kategori")

    def test_var_olan_ayar_ezilmez_kesif_ve_cli(self) -> None:
        self.uc_b_projesi()
        self.assertIn("**Şablon önerisi:** donanim-3b", kesif.kesif(self.kok))
        self.assertFalse((self.kok / ".yolharitasi.toml").exists(), "keşif yazmaz")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--kok", str(self.kok), "init"])
        self.assertEqual(yukle(self.kok).sablon, "donanim-3b", "--sablon verilmezse klasörden")
        with contextlib.redirect_stdout(io.StringIO()):
            main(["--kok", str(self.kok), "init", "--sablon", "yazilim"])
        self.assertEqual(yukle(self.kok).sablon, "donanim-3b", "var olan ayar ezilmez")


if __name__ == "__main__":
    unittest.main()
