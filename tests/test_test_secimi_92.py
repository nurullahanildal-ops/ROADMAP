"""MOT-KOS-92 (K-0236): işçi yalnız etkilenen testleri koşar; tam takım sürücüde, N işte bir, ayrı kopyada, parçalı."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import kos, olay
from yolharitasi.bicim import Madde

PY = sys.executable
TARIF = '\n[tarif]\ntest = "py -3.12 -m unittest discover -s tests -t ."\nlint = "uvx ruff check ."\n'


def _madde(*yollar: str, kimlik: str = "mot-x-1") -> Madde:
    return cast(Madde, SimpleNamespace(id=kimlik, alanlar={"dosyalar": [", ".join(yollar)]} if yollar else {}))


class TestSecimiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + TARIF, encoding="utf-8", newline="\n")
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        dosyalar = {
            "test_a.py": "from yolharitasi import islem, kos, olay\n",
            "test_b.py": "from yolharitasi.kanit import denetle\n",
            "test_c.py": "YOL = 'skills/yh/reference/kos.md'\n",
            "test_d.py": "from yolharitasi import (\n    ayar,\n    kanit,\n)\n",
            "test_e.py": "from .ornek import KasaTesti\nfrom yolharitasi.kosucu import x\n",
            "test_f.py": "with mock.patch('yolharitasi.kos.claude_calistir'):\n    pass\n",
            "ornek.py": "",
        }
        for ad, metin in dosyalar.items():
            (d / ad).write_text(metin, encoding="utf-8")

    def test_degisen_modulun_dogrudan_testleri_secilir(self) -> None:
        a = self.ayar
        self.assertEqual(kos.etkilenen_testler(a, ["motor/yolharitasi/kos.py"]), ["tests/test_a.py", "tests/test_f.py"])
        self.assertEqual(kos.etkilenen_testler(a, ["motor/yolharitasi/kanit.py"]), ["tests/test_b.py", "tests/test_d.py"])
        self.assertEqual(kos.etkilenen_testler(a, ["skills/yh/reference/kos.md"]), ["tests/test_c.py"])
        self.assertEqual(kos.etkilenen_testler(a, ["tests/ornek.py"]), ["tests/test_e.py"], "göreli içe aktarma")
        self.assertEqual(kos.etkilenen_testler(a, ["tests/test_b.py", "tests/"]), ["tests/test_b.py"], "dizin atlanır")
        self.assertEqual(kos.etkilenen_testler(a, ["motor/yolharitasi/yok_boyle.py"]), [])

    def test_komut_bicimleri(self) -> None:
        a = self.ayar
        self.assertEqual(
            kos.secili_komut(a, ["tests/test_a.py", "tests/test_b.py"]), "py -3.12 -m unittest tests.test_a tests.test_b"
        )
        self.assertEqual(
            kos.secili_komut(a, ["tests/test_a.py"], "python -m pytest -q"), "python -m pytest -q tests/test_a.py"
        )
        self.assertIsNone(kos.secili_komut(a, ["tests/test_a.py"], "npm test"))
        self.assertIsNone(kos.secili_komut(a, []))

    def test_paket_tam_takim_yerine_bagli_testleri_verir(self) -> None:
        st = kos.komut_satirlari(self.ayar, _madde("motor/yolharitasi/kos.py", "tests/"))
        metin = "\n".join(st)
        self.assertIn("komutlar: lint: uvx ruff check .", metin)
        self.assertIn("test (2 dosya, maddenin dosyalarına bağlı): py -3.12 -m unittest tests.test_a tests.test_f", metin)
        self.assertNotIn("discover", metin.split("tam takım komutu")[0], "işçiye tam takım komutu verilmez")
        self.assertIn("tam takımı işçi koşmaz", metin)

    def test_bagli_test_yoksa_tam_takim_verilmez(self) -> None:
        metin = "\n".join(kos.komut_satirlari(self.ayar, _madde("docs/yok.md")))
        self.assertIn("test: bağlı test bulunamadı; yazdığın testi koş", metin)

    def test_uzun_liste_dosyaya_yazilir(self) -> None:
        for i in range(40):
            (self.kok / "tests" / f"test_uzun_modul_adi_{i:02}.py").write_text("from yolharitasi import kos\n")
        satir = kos.test_satiri(self.ayar, _madde("motor/yolharitasi/kos.py"))
        dosya = self.kok / ".yolharitasi" / "testler" / "mot-x-1.txt"
        self.assertIn(f'py -3.12 -m unittest $(cat "{dosya.as_posix()}")', satir)
        self.assertNotIn("test_uzun_modul_adi_00", satir, "liste pakete girmez")
        ogeler = dosya.read_text(encoding="utf-8").split()
        self.assertEqual(len(ogeler), 42)
        self.assertIn("tests.test_uzun_modul_adi_39", ogeler)

    def test_taninmayan_test_komutu_aynen_kalir(self) -> None:
        a = self.ayar
        a.ham["tarif"] = {"test": "npm test"}
        self.assertEqual(kos.komut_satirlari(a, _madde("src/a.js")), ["test: npm test", mock.ANY])


class AltSurecKodlamaEkleTesti(KasaTesti):
    """MOT-VRM-30: .py dosyası olan her işte test_altsurec_kodlama listeye kendiliğinden eklenir."""

    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + TARIF, encoding="utf-8", newline="\n")
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        (d / "test_altsurec_kodlama.py").write_text("import unittest\n", encoding="utf-8")
        (d / "test_baglisiz.py").write_text("from yolharitasi import kos\n", encoding="utf-8")

    def test_py_dosyasinda_tarayici_eklenir(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["motor/yolharitasi/kos.py"])
        self.assertIn("tests/test_altsurec_kodlama.py", sonuc)

    def test_md_dosyasinda_tarayici_eklenmez(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["docs/readme.md"])
        self.assertNotIn("tests/test_altsurec_kodlama.py", sonuc)

    def test_tarayici_zaten_seciliyse_tekrar_eklenmez(self) -> None:
        sonuc = kos.etkilenen_testler(self.ayar, ["tests/test_altsurec_kodlama.py"])
        self.assertEqual(sonuc.count("tests/test_altsurec_kodlama.py"), 1)


class TamTakimTesti(KasaTesti):
    def test_sayac_son_baslangictan_beri_kapanan_isi_sayar(self) -> None:
        d = self.ayar.durum_dizini
        for _ in range(3):
            olay.yaz(d, "kos_kaydet", id="a", sonuc="tamam")
        olay.yaz(d, "kos_tam_takim_basla", sha="x")
        olay.yaz(d, "kos_kaydet", id="b", sonuc="tamam")
        olay.yaz(d, "kos_kaydet", id="c", sonuc="soru")
        olay.yaz(d, "kos_deneme", id="d", sonuc="kapanmadi")
        self.assertEqual(kos.tam_takim_sayaci(self.ayar), 1)

    def test_ozet_parcalari_toplar(self) -> None:
        cikti = (
            "....\nRan 10 tests in 2.0s\n\nOK (skipped=2)\n"
            "FAIL: test_x (tests.test_a.A.test_x)\nERROR: test_y (tests.test_b.B.test_y)\n"
            "Ran 5 tests in 1.0s\n\nFAILED (failures=1, errors=1)\n"
        )
        oz = kos.tam_takim_ozeti(cikti)
        self.assertEqual((oz["test"], oz["basarisiz"], oz["atlanan"]), (15, 2, 2))
        self.assertEqual(oz["dusen"], ["test_x (tests.test_a.A.test_x)", "test_y (tests.test_b.B.test_y)"])
        self.assertEqual(kos.tam_takim_ozeti("== 7 passed, 1 failed in 3s ==")["test"], 8)

    def test_havuz_butun_modulleri_buyuk_once_alir(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + TARIF + "\n[kos]\ntam_takim_paralel = 3\n", encoding="utf-8")
        (self.kok / "tests").mkdir()
        for i in range(7):
            (self.kok / "tests" / f"test_m{i}.py").write_text("#" * i)
        mods = kos.tam_takim_modulleri(self.ayar)
        self.assertEqual(mods, [f"tests.test_m{i}" for i in range(6, -1, -1)], "büyük dosya önce")
        k = kos.tam_takim_komutu(self.ayar, self.kok)
        self.assertIsInstance(k, list)
        self.assertEqual(k[3:5], ["3", "py -3.12 -m unittest"])
        self.assertEqual((self.kok / "moduller.txt").read_text(encoding="utf-8").split(), mods)
        self.ayar.ham.setdefault("kos", {})
        a = self.ayar
        a.ham["kos"]["tam_takim_paralel"] = 1
        self.assertEqual(kos.tam_takim_komutu(a, self.kok), "py -3.12 -m unittest discover -s tests -t .", "1: tek süreç")

    def test_tur_n_iste_bir_baslatir_testte_kapali(self) -> None:
        d = self.ayar.durum_dizini
        self.assertEqual(kos.tam_takim_her(self.ayar), 0, "testlerde YH_TAM_TAKIM=0: gerçek koşu doğmaz")
        cagri: list[tuple[bool, str]] = []

        def sahte(ayar: Any, gece: bool, saat: Any = None, madde: str = "") -> dict[str, Any]:
            cagri.append((gece, madde))
            olay.yaz(ayar.durum_dizini, "kos_tam_takim_basla", sha="x")
            return {}

        with mock.patch.dict(os.environ, {"YH_TAM_TAKIM": ""}), mock.patch.object(kos, "tam_takim_baslat", sahte):
            self.assertEqual(kos.tam_takim_her(self.ayar), kos.TAM_TAKIM_HER)
            for i in range(kos.TAM_TAKIM_HER - 1):
                olay.yaz(d, "kos_kaydet", id=f"m{i}", sonuc="tamam")
                kos.tam_takim_turu(self.ayar, False, f"m{i}")
            self.assertEqual(cagri, [], "N'ye varmadan başlamaz")
            olay.yaz(d, "kos_kaydet", id="son", sonuc="tamam")
            kos.tam_takim_turu(self.ayar, True, "son")
            self.assertEqual(cagri, [(True, "son")])
            kos.tam_takim_turu(self.ayar, False, "son", son=True)
            self.assertEqual(len(cagri), 1, "koşu sonu: biriken iş yoksa yeniden koşmaz")
            olay.yaz(d, "kos_kaydet", id="tek", sonuc="tamam")
            kos.tam_takim_turu(self.ayar, False, "tek", son=True)
            self.assertEqual(cagri[-1], (False, "tek"), "koşu sonu: N'ye varmayan birikim de koşar")


class TamTakimKopyaTesti(KasaTesti):
    """Gerçek git kopyası + gerçek alt süreç: HEAD geçici worktree'de koşar, çalışma ağacı etkilenmez."""

    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + f"\n[tarif]\ntest = '\"{PY}\" -m unittest discover -s tests -t .'\n\n[kos]\ntam_takim_paralel = 2\n",
            encoding="utf-8",
            newline="\n",
        )
        d = self.kok / "tests"
        d.mkdir()
        (d / "__init__.py").write_text("", encoding="utf-8")
        for i in range(3):
            (d / f"test_ok{i}.py").write_text(
                "import os, unittest\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n\n"
                "    @unittest.skipUnless(os.environ.get('YH_YAVAS_TEST') == '1', 'yavaş')\n"
                "    def test_yavas(self):\n        pass\n",
                encoding="utf-8",
            )
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "ilk")

    def _git(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, check=True, capture_output=True)

    def _bekle(self) -> dict[str, Any]:
        son = time.time() + 120
        while time.time() < son:
            r = kos.tam_takim_denetle(self.ayar)
            if r is not None:
                return r
            time.sleep(0.3)
        self.fail("tam takım bitmedi")

    def test_gunduz_gecer_yavaslar_atlanir_kopya_kalkar(self) -> None:
        (self.kok / "tests" / "test_ok0.py").write_text("raise SystemExit('commit edilmemiş değişiklik')\n", encoding="utf-8")
        k = kos.tam_takim_baslat(self.ayar, gece=False, madde="mot-x-1")
        assert k is not None
        self.assertEqual(len(k["parcalar"]), 1, "tek havuz sureci")
        self.assertIsNone(kos.tam_takim_baslat(self.ayar, gece=False), "yürüyen varken ikincisi başlamaz")
        self.assertIn("tam takım: sürüyor", kos.tam_takim_satiri(self.ayar) or "x")
        r = self._bekle()
        self.assertEqual((r["sonuc"], r["test"], r["basarisiz"], r["atlanan"]), ("geçti", 6, 0, 3), r)
        self.assertFalse(Path(k["hedef"]).exists(), "geçici kopya kaldırıldı")
        self.assertIsNone(kos.tam_takim_suruyor(self.ayar))
        self.assertIn("tam takım: geçti · 6 test, 0 başarısız", kos.tam_takim_satiri(self.ayar) or "")
        olaylar = [o["olay"] for o in olay.oku(self.ayar.durum_dizini)]
        self.assertIn("kos_tam_takim_basla", olaylar)
        self.assertIn("kos_tam_takim", olaylar)

    def test_gece_yavaslari_kosar_kirikta_sorun_acar_bir_kez(self) -> None:
        (self.kok / "tests" / "test_kirik.py").write_text(
            "import unittest\n\nclass K(unittest.TestCase):\n    def test_k(self):\n        self.fail('kırık')\n",
            encoding="utf-8",
        )
        self._git("add", "-A")
        self._git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "kırık")
        with mock.patch("yolharitasi.islem.sorun") as sorun:
            kos.tam_takim_baslat(self.ayar, gece=True, madde="mot-x-1")
            r = self._bekle()
            self.assertEqual((r["sonuc"], r["test"], r["basarisiz"], r["atlanan"]), ("kırık", 7, 1, 0), r)
            self.assertEqual(r["dusen"], ["test_k (tests.test_kirik.K.test_k)"])
            sorun.assert_called_once()
            self.assertEqual(sorun.call_args.args[1], "mot-x-1")
            self.assertEqual(sorun.call_args.args[3], "hata")
            kos.tam_takim_baslat(self.ayar, gece=True, madde="mot-x-2")
            self._bekle()
            sorun.assert_called_once()  # aynı düşen liste ikinci kez sorun açmaz

    def test_coken_parca_kirik_sayilir(self) -> None:
        # bir parça sonuç satırı vermeden ölürse (sözdizimi, içe aktarma, süreç çıkışı) "geçti" sayılmaz
        (self.kok / "tests" / "test_ok1.py").write_text("import os\nos._exit(3)\n", encoding="utf-8")
        self._git("add", "-A")
        self._git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "çöken")
        kos.tam_takim_baslat(self.ayar, gece=False)
        r = self._bekle()
        self.assertEqual(r["sonuc"], "kırık", r)
        self.assertIn("tests.test_ok1 (sonuçsuz, çıkış 3)", r["dusen"], r)
        with mock.patch.object(kos, "tam_takim_paralel", return_value=1):  # tek süreç: bütün koşu sonuçsuz
            kos.tam_takim_baslat(self.ayar, gece=False)
            r = self._bekle()
        self.assertEqual(r["sonuc"], "kırık", r)
        self.assertTrue(any(d.startswith("parça 1 sonuçsuz") for d in r["dusen"]), r)
