"""MOT-KOS-119: sürücünün tam takımı uzak makinede (sahte uzak çalıştırıcı ve sahte git; gerçek ağ yok)."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, makine, olay, uzak_ssh
from yolharitasi.hata import YhHata

PY = sys.executable
M = makine.Makine(ad="laptop", ssh="kul@ana", kok="D:/proje", cikti="D:/cikti", python="py -3.14")
OZET = "FAIL: test_x (tests.test_a.A.test_x)\nRan 7 tests in 3.1s\nFAILED (failures=1, skipped=2)"


class PythonAyari(unittest.TestCase):
    def test_ontanim_ve_ayar(self) -> None:
        taban = {"ad": "a", "ssh": "k@h", "kok": "D:/p"}
        self.assertEqual(makine._makine(taban, 1).python, "py -3")
        self.assertEqual(makine._makine({**taban, "python": "py -3.14"}, 1).python, "py -3.14")

    def test_bozuk_deger_reddedilir(self) -> None:
        for v in ("", 'py "x"', "py\n-3", 3):
            with self.assertRaises(YhHata):
                makine._makine({"ad": "a", "ssh": "k@h", "kok": "D:/p", "python": v}, 1)


def _sahte_git(kok: Path, argv: list[str]) -> tuple[int, str]:
    return 0, ""


class SahteUzak:
    """Hem `uzak.calistir`ın uzak betiğini hem günlük süzme sorgusunu yanıtlar."""

    def __init__(self, kod: int = 0, ozet: str = OZET) -> None:
        self.kod, self.ozet = kod, ozet
        self.betikler: list[str] = []

    def kos(self, m: makine.Makine, bt: str, zaman: float) -> uzak_ssh.Sonuc:
        self.betikler.append(bt)
        return uzak_ssh.Sonuc(0, f"YH|kod|{self.kod}\nYH|log|D:/cikti/a.log", "")

    def sorgu(self, m: makine.Makine, bt: str, **kw: Any) -> uzak_ssh.Sonuc:
        self.betikler.append(bt)
        return uzak_ssh.Sonuc(0, self.ozet, "")


class UzakKomut(KasaTesti):
    def test_python_ayari_ve_ortam(self) -> None:
        k = kos.uzak_tam_takim_komutu(self.ayar, M, self.kok, gece=True)
        self.assertIn("py -3.14 -m unittest discover", k)
        self.assertIn("YH_YAVAS_TEST='1'", k)
        self.assertIn("YH_TARAYICI='0'", k)
        self.assertNotIn("py -3.12", k)

    def test_motor_deposunda_surec_havuzu(self) -> None:
        d = self.kok / "motor" / "yolharitasi"
        d.mkdir(parents=True)
        (d / "kos.py").write_text("", encoding="utf-8")
        with mock.patch.object(kos, "_test_komutu", lambda a: "py -3.12 -m unittest discover -s tests -t ."):
            k = kos.uzak_tam_takim_komutu(self.ayar, M, self.kok, gece=False)
        self.assertIn("py -3.14 -c ", k)
        self.assertIn("kos.uzak_havuz(0, 'tests', '.')", k)  # ayarsız: uzak makine kendi sayısını seçer
        self.assertLess(len(k), 1000)

    def test_ozet_gunlukten_suzulur(self) -> None:
        u = SahteUzak()
        c = kos.uzak_tam_takim_ciktisi(M, self.kok, "x", git=_sahte_git, uzakta=u.kos, sorgu=u.sorgu)
        oz = kos.tam_takim_ozeti(c)
        self.assertEqual((oz["test"], oz["basarisiz"], oz["atlanan"]), (7, 1, 2))
        self.assertEqual(oz["dusen"], ["test_x (tests.test_a.A.test_x)"])
        self.assertIn("D:/cikti/a.log", u.betikler[-1])

    def test_sonucsuz_uzak_kosu_hata(self) -> None:
        for u in (SahteUzak(kod=1, ozet=""), SahteUzak(ozet="")):
            with self.assertRaises(YhHata):
                kos.uzak_tam_takim_ciktisi(M, self.kok, "x", git=_sahte_git, uzakta=u.kos, sorgu=u.sorgu)


class MakineSecimi(KasaTesti):
    def _sec(self, sorgu: Any, makineler: dict[str, makine.Makine] | None = None) -> tuple[Any, str]:
        a = self.ayar
        a.ham.setdefault("kos", {})["tam_takim_makine"] = "laptop"
        with mock.patch.object(makine, "yukle", lambda ham: {"laptop": M} if makineler is None else makineler):
            return kos.tam_takim_makinesi(a, sorgu=sorgu)

    def test_ayar_yoksa_uzaga_sorulmaz(self) -> None:
        def patla(*a: Any, **k: Any) -> Any:
            raise AssertionError("sorulmamalı")

        self.assertEqual(kos.tam_takim_makinesi(self.ayar, sorgu=patla), (None, ""))

    def test_ulasilan_makine_secilir(self) -> None:
        self.assertEqual(self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "YH|son|ok", "")), (M, ""))

    def test_ulasilamayan_makine_nedenle_yerel(self) -> None:
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(255, "", "baglanti reddedildi"))
        self.assertIsNone(m)
        self.assertIn("ulaşılamadı", neden)
        self.assertIn("baglanti reddedildi", neden)

    def test_yuk_esigi_asilmissa_yerel(self) -> None:
        yuklu = makine.Makine(ad="laptop", ssh="k@h", kok="D:/p", cikti="D:/c", yuk=makine.YukEsigi(pil_alti=50))
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "YH|pil|10\nYH|son|ok", ""), {"laptop": yuklu})
        self.assertIsNone(m)
        self.assertIn("pil", neden)

    def test_acik_olmayan_makine_nedenle_yerel(self) -> None:
        m, neden = self._sec(lambda *a, **k: uzak_ssh.Sonuc(0, "", ""), {})
        self.assertIsNone(m)
        self.assertIn("laptop", neden)


class SurucuAkisi(KasaTesti):
    """Gerçek git deposu; arka plan koşucusu ya sahte betik ya da gerçek koşucu (makine tanımsız: yerele düşer)."""

    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + f"\n[tarif]\ntest = '\"{PY}\" -m unittest discover -s tests -t .'\n\n"
            "[kos]\ntam_takim_paralel = 1\ntam_takim_makine = \"laptop\"\n",
            encoding="utf-8",
            newline="\n",
        )
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (d / "test_bir.py").write_text(
            "import unittest\n\nclass B(unittest.TestCase):\n    def test_bir(self):\n        pass\n", encoding="utf-8"
        )
        for a in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "x"]):
            subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _bitir(self) -> dict[str, Any]:
        son = time.time() + 120
        while time.time() < son:
            if r := kos.tam_takim_denetle(self.ayar):
                return r
            time.sleep(0.2)
        self.fail("tam takım bitmedi")

    def _olay(self) -> dict[str, Any]:
        return next(o for o in reversed(olay.oku(self.ayar.durum_dizini)) if o.get("olay") == "kos_tam_takim")

    def test_uzak_sonuc_ayni_bicimde_olaya_yazilir(self) -> None:
        def sahte(is_dosyasi: Path) -> list[str]:
            veri = json.loads(is_dosyasi.read_text(encoding="utf-8"))
            self.assertEqual(veri["makine"], "laptop")
            betik = (
                "import json, sys\n"
                f"print({OZET!r})\n"
                "open(sys.argv[1], 'w', encoding='utf-8').write(json.dumps({'makine': 'laptop'}))\n"
            )
            return [PY, "-c", betik, veri["sonuc"]]

        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (M, "")), \
                mock.patch.object(kos, "uzak_kosucu_komutu", sahte):
            self.assertIsNotNone(kos.tam_takim_baslat(self.ayar, gece=False))
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["basarisiz"], r["makine"]), ("kırık", 7, 1, "laptop"))
        o = self._olay()
        self.assertEqual(o["dusen"], ["test_x (tests.test_a.A.test_x)"])
        self.assertIn("sure", o)
        self.assertIn("makine laptop", kos.tam_takim_satiri(self.ayar) or "")

    def test_baslarken_ulasilamazsa_yerelde_ve_neden_olayda(self) -> None:
        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (None, "laptop ulaşılamadı: x")):
            kos.tam_takim_baslat(self.ayar, gece=False)
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["makine"]), ("geçti", 1, "yerel"))
        self.assertEqual(self._olay()["uzak_neden"], "laptop ulaşılamadı: x")

    def test_kosu_sirasinda_uzak_duserse_gercek_kosucu_yerele_doner(self) -> None:
        with mock.patch.object(kos, "tam_takim_makinesi", lambda a: (M, "")):  # projede `makineler` kapalı
            kos.tam_takim_baslat(self.ayar, gece=False)
        r = self._bitir()
        self.assertEqual((r["sonuc"], r["test"], r["makine"]), ("geçti", 1, "yerel"))
        self.assertIn("laptop", r["uzak_neden"])


if __name__ == "__main__":
    unittest.main()
