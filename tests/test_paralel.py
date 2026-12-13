"""tests/paralel.py: yeniden koşu (kararsız test), GitHub bildirimleri, adım özeti ve JSON özet."""

from __future__ import annotations

import io
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests import paralel


def sonuc(modul: str, kosan: int = 2, hata: str | None = None, basarisiz: str | None = None) -> dict[str, Any]:
    return {
        "modul": modul, "sure": 0.01, "kosan": kosan,
        "hatalar": [(f"test_x ({modul}.T.test_x)", f"Traceback\n  ...\n{hata}\n")] if hata else [],
        "basarisiz": [(f"test_y ({modul}.T.test_y)", f"Traceback\n{basarisiz}\n")] if basarisiz else [],
        "atlanan": 0, "beklenen_hata": 0, "beklenmeyen_basari": [],
    }


class Sahte:
    """Modül başına sıralı sonuç listesi; çağrı sırası ve eşzamanlılık kaydedilir."""

    def __init__(self, plan: dict[str, list[dict[str, Any]]]) -> None:
        self.plan = {m: list(v) for m, v in plan.items()}
        self.cagri: list[tuple[str, int]] = []  # (modül, o an süren başka çağrı sayısı)
        self._kilit = threading.Lock()
        self._suren = 0

    def __call__(self, modul: str) -> dict[str, Any]:
        with self._kilit:
            self.cagri.append((modul, self._suren))
            self._suren += 1
        try:
            return self.plan[modul].pop(0)
        finally:
            with self._kilit:
                self._suren -= 1


class ParalelTesti(unittest.TestCase):
    def setUp(self) -> None:
        # CI'da GITHUB_STEP_SUMMARY gerçek adım özetidir: sahte koşular oraya tablo yazmasın (2026-12-13'te yakalandı)
        ortam = mock.patch.dict(os.environ)
        ortam.start()
        self.addCleanup(ortam.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def test_gercek_adim_ozeti_kirlenmez(self) -> None:
        self.assertNotIn("GITHUB_STEP_SUMMARY", os.environ)

    def kos(self, plan: dict[str, list[dict[str, Any]]], **ek: Any) -> tuple[int, str, str, Sahte]:
        sahte = Sahte(plan)
        akis, cikti = io.StringIO(), io.StringIO()
        rc = paralel.kos(list(plan), 3, akis, calistirici=sahte, cikti=cikti, **ek)
        return rc, akis.getvalue(), cikti.getvalue(), sahte

    def test_hepsi_gecer(self) -> None:
        rc, akis, cikti, _ = self.kos({"tests.test_a": [sonuc("tests.test_a")], "tests.test_b": [sonuc("tests.test_b", 3)]})
        self.assertEqual(rc, 0)
        self.assertIn("Ran 5 tests in", akis)
        self.assertTrue(akis.rstrip().endswith("OK"), akis)
        self.assertEqual(cikti, "", "--gh yokken bildirim yok")

    def test_dusen_modul_kirmizi_ve_dokum(self) -> None:
        rc, akis, _, _ = self.kos({"tests.test_a": [sonuc("tests.test_a", hata="ValueError: bozuk")]})
        self.assertEqual(rc, 1)
        self.assertIn("ERROR: test_x (tests.test_a.T.test_x)", akis)
        self.assertIn("ValueError: bozuk", akis)
        self.assertIn("FAILED (errors=1)", akis)

    def test_yeniden_gecerse_kararsiz_ve_yesil(self) -> None:
        plan = {
            "tests.test_a": [sonuc("tests.test_a", basarisiz="AssertionError: 1 != 2"), sonuc("tests.test_a")],
            "tests.test_b": [sonuc("tests.test_b")],
            "tests.test_c": [sonuc("tests.test_c")],
        }
        rc, akis, _, sahte = self.kos(plan, yeniden=1)
        self.assertEqual(rc, 0, akis)
        self.assertIn("Kararsız (yeniden koşunca geçti): tests.test_a\n", akis)
        self.assertTrue(akis.rstrip().endswith("OK"), akis)
        self.assertNotIn("AssertionError", akis, "geçen yeniden koşunun eski dökümü yazılmaz")
        # yeniden koşu en sonda ve tek başına: ilk üç çağrı bitmiş, o an süren başka çağrı yok
        self.assertEqual(len(sahte.cagri), 4)
        self.assertEqual(sahte.cagri[-1], ("tests.test_a", 0))

    def test_yeniden_de_duserse_kirmizi(self) -> None:
        a = sonuc("tests.test_a", hata="OSError: yok")
        rc, akis, _, sahte = self.kos({"tests.test_a": [a, a, a]}, yeniden=2)
        self.assertEqual(rc, 1)
        self.assertEqual(len(sahte.cagri), 3, "ilk koşu + 2 yeniden")
        self.assertNotIn("Kararsız", akis)
        self.assertIn("FAILED (errors=1)", akis)

    def test_yeniden_sifirsa_tekrar_yok(self) -> None:
        rc, _, _, sahte = self.kos({"tests.test_a": [sonuc("tests.test_a", hata="X: y"), sonuc("tests.test_a")]})
        self.assertEqual(rc, 1)
        self.assertEqual(len(sahte.cagri), 1)

    def test_gh_hata_ve_uyari_bildirimi(self) -> None:
        plan = {
            "tests.test_a": [sonuc("tests.test_a", hata="KeyError: 'x'"), sonuc("tests.test_a", hata="KeyError: 'x'")],
            "tests.test_b": [sonuc("tests.test_b", basarisiz="AssertionError: %50, a:b"), sonuc("tests.test_b")],
        }
        rc, _, cikti, _ = self.kos(plan, yeniden=1, gh=True)
        self.assertEqual(rc, 1)
        satirlar = cikti.splitlines()
        self.assertIn(
            "::error file=tests/test_a.py,title=Test düştü::test_x (tests.test_a.T.test_x): KeyError: 'x'", satirlar
        )
        uyari = [s for s in satirlar if s.startswith("::warning ")]
        self.assertEqual(len(uyari), 1, cikti)
        self.assertTrue(uyari[0].startswith("::warning file=tests/test_b.py,title=Kararsız test::"), uyari)
        self.assertIn("AssertionError: %2550, a:b", uyari[0], "veride % kaçar, : ve , kalır")

    def test_gh_adim_ozeti(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "ozet.md"
            yol.write_text("önceki adım\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(yol)}):
                self.kos({"tests.test_a": [sonuc("tests.test_a", hata="X: a|b")]}, gh=True)
            metin = yol.read_text(encoding="utf-8")
        self.assertTrue(metin.startswith("önceki adım\n"), "özet dosyasına eklenir")
        self.assertIn("### Testler düştü", metin)
        self.assertIn("| Koşan | Hata | Başarısız | Atlanan | Kararsız | Süre | Süreç |", metin)
        self.assertIn("| `tests.test_a` | düştü | test_x (tests.test_a.T.test_x): X: a\\|b |", metin)

    def test_gh_yokken_adim_ozeti_yazilmaz(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "ozet.md"
            with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(yol)}):
                self.kos({"tests.test_a": [sonuc("tests.test_a")]})
            self.assertFalse(yol.exists())

    def test_ozet_json(self) -> None:
        plan = {
            "tests.test_a": [sonuc("tests.test_a", basarisiz="E: 1"), sonuc("tests.test_a")],
            "tests.test_b": [sonuc("tests.test_b", 3, hata="E: 2"), sonuc("tests.test_b", 3, hata="E: 2")],
        }
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "alt" / "ozet.json"
            self.kos(plan, yeniden=1, ozet=yol)
            veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertFalse(veri["basarili"])
        self.assertEqual((veri["kosan"], veri["hata"], veri["basarisiz"], veri["is_sayisi"]), (5, 1, 0, 3))
        self.assertEqual(list(veri["dusen"]), ["tests.test_b"])
        self.assertEqual(list(veri["kararsiz"]), ["tests.test_a"])
        self.assertTrue(veri["moduller"]["tests.test_b"]["dustu"])

    def test_kacis(self) -> None:
        self.assertEqual(paralel.gh_veri("a%b\r\nc"), "a%25b%0D%0Ac")
        self.assertEqual(paralel.gh_ozellik("a:b,c%"), "a%3Ab%2Cc%25")
        self.assertEqual(paralel.modul_dosyasi("tests.test_kos"), "tests/test_kos.py")

    def test_ilk_hata_cok_satirli_izden_son_satir(self) -> None:
        s = sonuc("tests.test_a", hata="AssertionError: x\n\n")
        self.assertEqual(paralel.ilk_hata(s), "test_x (tests.test_a.T.test_x): AssertionError: x")

    def test_ilk_hata_istisna_satiri_fark_satiri_degil(self) -> None:
        """assertEqual izi istisna satırından sonra `- a` / `+ b` fark satırları taşır: bildirim istisna satırını gösterir."""
        iz = (
            "Traceback (most recent call last):\n  File \"t.py\", line 3, in test_x\n    self.assertEqual(a, b)\n"
            "AssertionError: 'tests/test_kos.py' != 'BOZUK'\n- tests/test_kos.py\n+ BOZUK\n"
        )
        s = {**sonuc("tests.test_a"), "basarisiz": [("test_x (tests.test_a.T.test_x)", iz)]}
        self.assertEqual(paralel.ilk_hata(s), "test_x (tests.test_a.T.test_x): AssertionError: 'tests/test_kos.py' != 'BOZUK'")
        zincir = "Traceback (most recent call last):\n  File \"m.py\", line 1\nyolharitasi.hata.YhHata: madde yok: BE-YUV-2\n"
        s = {**sonuc("tests.test_a"), "hatalar": [("test_y (tests.test_a.T.test_y)", zincir)]}
        self.assertEqual(paralel.ilk_hata(s), "test_y (tests.test_a.T.test_y): yolharitasi.hata.YhHata: madde yok: BE-YUV-2")

    def test_coken_isci_hata_sayilir(self) -> None:
        def coker(modul: str) -> dict[str, Any]:
            raise RuntimeError("süreç düştü")

        akis = io.StringIO()
        rc = paralel.kos(["tests.test_a"], 1, akis, calistirici=coker, cikti=io.StringIO())
        self.assertEqual(rc, 1)
        self.assertIn("RuntimeError: süreç düştü", akis.getvalue())

    def test_negatif_yeniden_reddedilir(self) -> None:
        with mock.patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit) as c:
            paralel.main(["--yeniden", "-1"])
        self.assertEqual(c.exception.code, 2)

    def test_gercek_surecte_modul_kosar(self) -> None:
        """Enjeksiyonsuz yol: işçi süreç gerçek modülü yükler, sonuç süreçler arası taşınır."""
        akis = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "o.json"
            rc = paralel.kos(["tests.test_olay_zombi"], 1, akis, ozet=yol, cikti=io.StringIO())
            veri = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(rc, 0, akis.getvalue())
        self.assertGreater(veri["kosan"], 5)


if __name__ == "__main__":
    unittest.main()
