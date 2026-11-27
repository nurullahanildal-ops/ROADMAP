"""Yarım projede taban (MOT-BAS-2c): build + test kişi onayıyla bir kez; kırmızılar ilk sorun kayıtları."""

from __future__ import annotations

import contextlib
import io
import sys
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import kesif, taban
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

PY = sys.executable.replace("\\", "/")

TESTLER = """import unittest


class Deneme(unittest.TestCase):
    def test_gecer(self):
        self.assertTrue(True)

    def test_kirik(self):
        self.assertEqual(1, 2)

    def test_hatali(self):
        raise RuntimeError("bozuk")
"""


class TabanTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("tests/__init__.py", "")
        self.yaz("tests/test_a.py", TESTLER)
        self.yaz("pkg/__init__.py", "")
        self.yaz("pkg/a.py", "import os\n")
        sayac = "open('sayac.txt', 'a').write('x')"
        lint = "print('pkg/a.py:1:1: F401 os imported but unused'); raise SystemExit(1)"
        ek = (
            "\n[tarif]\n"
            f"build = '''\"{PY}\" -c \"{sayac}\"'''\n"
            f"test = '''\"{PY}\" -m unittest discover -s tests -t .'''\n"
            f"lint = '''\"{PY}\" -c \"{lint}\"'''\n"
            "dev = 'sunucu-baslat'\n"
        )
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write(ek)

    def sayac(self) -> int:
        y = self.kok / "sayac.txt"
        return len(y.read_text(encoding="utf-8")) if y.is_file() else 0

    def sorun_notlari(self) -> list[Path]:
        return sorted((self.kok / "yol-haritasi" / "sorunlar").glob("S-*.md"))

    def test_onaysiz_calistirmaz(self) -> None:
        cikti = taban.calistir(self.ayar, False, False, False, None, None)
        self.assertIn("kişi onayıyla `--onay`", cikti)
        self.assertIn("- build:", cikti)
        self.assertNotIn("sunucu-baslat", cikti, "sunucu başlatan komut tabana girmez")
        self.assertEqual(self.sayac(), 0, "onaysız hiçbir komut çalışmaz")
        with self.assertRaises(PermissionError):
            taban.al(self.ayar, onay=False)
        with self.assertRaises(YhHata):
            taban.calistir(self.ayar, False, False, True, "be-ses-2", None)
        with self.assertRaises(YhHata):
            taban.calistir(self.ayar, True, False, True, None, None)
        self.assertEqual(self.sayac(), 0)
        self.assertFalse(taban.oku(self.ayar))

    def test_bir_kez_kirmizilar_sorun(self) -> None:
        cikti = taban.calistir(self.ayar, True, False, True, "be-ses-2", None)
        self.assertEqual(self.sayac(), 1)
        v = taban.oku(self.ayar)
        self.assertEqual(list(v["sonuc"]), ["build", "test", "lint"], "derle önce")
        self.assertTrue(v["sonuc"]["build"]["ok"])
        t = v["sonuc"]["test"]
        self.assertFalse(t["ok"])
        self.assertEqual(sorted(t["kirmizi"]), ["tests.test_a.Deneme.test_hatali", "tests.test_a.Deneme.test_kirik"])
        self.assertEqual(t["dosyalar"], ["tests/test_a.py"])
        self.assertTrue(t["ozet"].startswith("FAILED"), t["ozet"])
        self.assertEqual(v["sonuc"]["lint"]["kirmizi"], ["pkg/a.py:1"])
        self.assertIn("Yazıldı: 2 sorun", cikti)
        self.assertIn("KIRIK (önceden var)", cikti)

        notlar = self.sorun_notlari()
        self.assertEqual(len(notlar), 2)
        metinler = [p.read_text(encoding="utf-8") for p in notlar]
        self.assertTrue(all("etiket: taban" in m and "önceden var" in m for m in metinler))
        self.assertTrue(any("tests.test_a.Deneme.test_kirik" in m for m in metinler))
        self.assertTrue(all("Traceback" not in m for m in metinler), "ham çıktı nota girmez")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-2").kutu, "!", "kırmızı düğümü engeller: önce kırığı onar")
        cozum = [m for m in h.maddeler.values() if (m.deger("ice") or "").startswith(taban.ANAHTAR_ON)]
        self.assertEqual(len(cozum), 2)
        self.assertTrue(all(m.deger("oncelik") == "P0" and m.deger("bulundu") == "be-ses-2" for m in cozum))
        test_cozum = next(m for m in cozum if m.deger("dosyalar") == "tests/test_a.py")
        self.assertIn("Taban test kırmızı", test_cozum.baslik)
        sorunlar = {v["sonuc"][a].get("sorun") for a in ("test", "lint")}
        self.assertEqual(sorunlar, {m.deger("sorun") for m in cozum}, "sorun kimliği tabana yazıldı")
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])

        # bir kez: ikinci çağrı çalıştırmaz, sorunu yeniden yazmaz
        ikinci = taban.calistir(self.ayar, True, False, True, "be-ses-2", None)
        self.assertEqual(self.sayac(), 1)
        self.assertIn("zaten alınmış", ikinci)
        self.assertIn("Yazıldı: 0 sorun (engel + P0 çözüm), 2 zaten var", ikinci)
        self.assertEqual(len(self.sorun_notlari()), 2)

        # yeniden: kişi isteyince; aynı kırmızı yeni sorun açmaz, sorun kimliği korunur
        taban.calistir(self.ayar, True, True, True, "be-ses-2", None)
        self.assertEqual(self.sayac(), 2)
        self.assertEqual(len(self.sorun_notlari()), 2)
        v2 = taban.oku(self.ayar)
        self.assertEqual({v2["sonuc"][a].get("sorun") for a in ("test", "lint")}, sorunlar)

    def test_temiz_taban_sorun_acmaz(self) -> None:
        self.yaz("tests/test_a.py", "import unittest\n\n\nclass D(unittest.TestCase):\n    def test_x(self):\n        pass\n")
        ayar = (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8")
        ayar = ayar[: ayar.index("lint = ")] + "dev = 'sunucu-baslat'\n"
        (self.kok / ".yolharitasi.toml").write_text(ayar, encoding="utf-8", newline="\n")
        cikti = taban.calistir(self.ayar, True, False, True, "be-ses-2", None)
        self.assertIn("- test: geçti", cikti)
        self.assertIn("Yazıldı: 0 sorun", cikti)
        self.assertEqual(self.sorun_notlari(), [])
        self.assertNotEqual(self.harita().madde("be-ses-2").kutu, "!")

    def test_ayristir(self) -> None:
        kok = self.kok
        u = "FAIL: test_x (tests.test_a.D.test_x)\nERROR: test_y (tests.test_a.D)\n----\n"
        u += "Ran 3 tests in 0.1s\n\nFAILED (failures=1, errors=1)\n"
        a = taban.ayristir("test", u, kok)
        self.assertEqual(a["kirmizi"], ["tests.test_a.D.test_x", "tests.test_a.D.test_y"], "3.11 ve eski biçim")
        self.assertEqual(a["dosyalar"], ["tests/test_a.py"])
        self.assertEqual(a["ozet"], "FAILED (failures=1, errors=1)")
        p = "FAILED tests/test_b.py::test_z - assert 0\nERROR tests/test_c.py\n==== 1 failed, 4 passed in 0.2s ====\n"
        a = taban.ayristir("test", p, kok)
        self.assertEqual(a["kirmizi"], ["tests/test_b.py::test_z", "tests/test_c.py"])
        self.assertEqual(a["dosyalar"], ["tests/test_b.py", "tests/test_c.py"])
        self.assertEqual(a["ozet"], "==== 1 failed, 4 passed in 0.2s ====")
        j = " FAIL  src/kart.test.tsx\n  ● kart › çizer\nTests:       1 failed, 9 passed, 10 total\n"
        a = taban.ayristir("test", j, kok)
        self.assertEqual(a["kirmizi"], ["src/kart.test.tsx"])
        self.assertEqual(a["ozet"], "Tests:       1 failed, 9 passed, 10 total")
        m = "pkg/a.py:1: error: Name 'x' is not defined\nyok/b.py:2: error: z\n"
        m += "Found 2 errors in 2 files (checked 3 source files)\n"
        a = taban.ayristir("tip", m, kok)
        self.assertEqual(a["kirmizi"], ["pkg/a.py:1"], "var olmayan dosya kırmızı sayılmaz")
        self.assertEqual(a["ozet"], "Found 2 errors in 2 files (checked 3 source files)")
        self.assertEqual(taban.ayristir("build", "derleyici yok\n", kok)["ozet"], "derleyici yok")

    def test_komut_esleme(self) -> None:
        ayar = (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8")
        ayar = ayar[: ayar.index("[tarif]")] + "[tarif]\ntypecheck = 'tc'\nderle = 'mk'\nstart = 'srv'\ntest = 't'\n"
        (self.kok / ".yolharitasi.toml").write_text(ayar, encoding="utf-8", newline="\n")
        self.assertEqual(taban.komutlar(self.ayar), {"build": "mk", "test": "t", "tip": "tc"})

    def test_cli_ve_eski_komut(self) -> None:
        def kos(*argv: str) -> str:
            c = io.StringIO()
            with contextlib.redirect_stdout(c):
                self.assertEqual(main(["--kok", str(self.kok), *argv]), 0)
            return c.getvalue()

        self.assertIn("Çalışacak", kos("yarim", "taban"))
        self.assertEqual(self.sayac(), 0)
        c = kos("taban", "--onay")
        self.assertIn("KIRIK (önceden var)", c)
        self.assertIn("Kırmızılar sorun olsun: `--uygula --dugum <ID>`.", c)
        self.assertEqual(self.sayac(), 1)
        self.assertIn("zaten alınmış", kos("taban", "--onay"), "eski komut da bir kez")
        self.assertTrue(kesif.taban(self.ayar, onay=False)["eski"], "taban varken onaysız okunur, çalışmaz")
        self.assertEqual(self.sayac(), 1)
        kos("taban", "--onay", "--yeniden")
        self.assertEqual(self.sayac(), 2)
        c = kos("yarim", "taban", "--uygula", "--dugum", "be-ses-2")
        self.assertIn("zaten alınmış", c, "taban varken --uygula onaysız yazar (komut çalışmaz)")
        self.assertIn("Yazıldı: 2 sorun", c)
        self.assertEqual(self.sayac(), 2)
        self.assertIn("önceden kırık: test, lint", kesif.etki(self.ayar, "pkg/a.py"))
