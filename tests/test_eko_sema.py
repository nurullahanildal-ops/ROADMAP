"""EKO-CKR-10a: şema bicim 2 (proje hiyerarşisi) ve bicim 1'den göç."""

from __future__ import annotations

import tempfile
import tomllib
import unittest
from pathlib import Path

from yolharitasi.eko import katalog, sema

YENI = """bicim = 2
[[proje]]
ad = "sirket"
tur = "sirket"
[[proje]]
ad = "goz"
ust = "sirket"
tur = "motor"
gorunen = "Varez Göz"
modul = { cekirdek = "src/cekirdek", arayuz = "arayuz" }
"""


class Bicim2Testleri(unittest.TestCase):
    def test_yeni_alanlar_gecerli(self) -> None:
        self.assertEqual(sema.dogrula(tomllib.loads(YENI)), [])

    def test_bicim1_yeni_alani_tanimaz(self) -> None:
        for alan, deger in (("ust", "a"), ("gorunen", "A"), ("modul", {})):
            h = sema.dogrula({"bicim": 1, "proje": [{"ad": "p", alan: deger}]})
            self.assertTrue(any(f"bilinmeyen alan: {alan}" in x for x in h), h)

    def test_tur_yalniz_bicim2_de_sinirli(self) -> None:
        kayit = [{"ad": "p", "tur": "oyun"}]
        self.assertEqual(sema.dogrula({"bicim": 1, "proje": kayit}), [])
        self.assertTrue(any("proje.tur" in x for x in sema.dogrula({"bicim": 2, "proje": kayit})))
        for t in sema.PROJE_TURLERI:
            self.assertEqual(sema.dogrula({"bicim": 2, "proje": [{"ad": "p", "tur": t}]}), [])

    def test_modul_yalniz_goreli_yol(self) -> None:
        for kotu in ("/etc", "C:\\x", "C:x", "~/x", "../dis", "a/../../b", "a\\..\\b", "", 5):
            with self.subTest(kotu=kotu):
                self.assertTrue(sema.kayit_dogrula("proje", {"ad": "p", "modul": {"m": kotu}}))
        self.assertTrue(sema.kayit_dogrula("proje", {"ad": "p", "modul": ["x"]}))

    def test_bos_ve_bozuk_ust(self) -> None:
        for kotu in ("", "  ", "a/b", 3):
            with self.subTest(kotu=kotu):
                self.assertTrue(sema.kayit_dogrula("proje", {"ad": "p", "ust": kotu}))

    def test_katalog_bicim2_belgesini_okur(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "p.toml").write_text(YENI, encoding="utf-8")
            k = katalog.projeler(Path(d))
        self.assertEqual(k.hatalar, ())
        self.assertEqual([p.ad for p in k.projeler], ["sirket", "goz"])


class DonguTestleri(unittest.TestCase):
    def _hatalar(self, *ciftler: tuple[str, str]) -> list[str]:
        kayitlar = [{"ad": a, **({"ust": u} if u else {})} for a, u in ciftler]
        return [h for h in sema.dogrula({"bicim": 2, "proje": kayitlar}) if "döngülü" in h]

    def test_kendine_ust(self) -> None:
        self.assertEqual(self._hatalar(("a", "a")), ["proje: döngülü ust zinciri: a > a"])

    def test_dongu_bir_kez_raporlanir(self) -> None:
        h = self._hatalar(("d", "a"), ("a", "b"), ("b", "c"), ("c", "a"))
        self.assertEqual(h, ["proje: döngülü ust zinciri: a > b > c > a"])

    def test_derin_zincir_ve_bilinmeyen_ust_gecerli(self) -> None:
        zincir = [(f"p{i}", f"p{i + 1}") for i in range(2000)]
        self.assertEqual(self._hatalar(*zincir), [])


class GocTestleri(unittest.TestCase):
    def test_bicim1_goc_sonrasi_gecerli(self) -> None:
        eski = {"bicim": 1, "proje": [{"ad": "p", "tur": "oyun", "etiketler": ["x"]}, {"ad": "q", "tur": "arac"}]}
        yeni = sema.goc(eski)
        self.assertEqual(sema.dogrula(yeni), [])
        self.assertEqual(yeni["bicim"], 2)
        self.assertEqual(yeni["proje"][0], {"ad": "p", "etiketler": ["x", "oyun"], "gorunen": "p"})
        self.assertEqual(yeni["proje"][1], {"ad": "q", "tur": "arac", "gorunen": "q"})
        self.assertEqual(eski["proje"][0], {"ad": "p", "tur": "oyun", "etiketler": ["x"]})  # girdi değişmez

    def test_baska_bicim_dokunulmaz(self) -> None:
        for belge in ({"bicim": 2}, {"bicim": 3}, {"bicim": True}, {}):
            self.assertIs(sema.goc(belge), belge)


if __name__ == "__main__":
    unittest.main()
