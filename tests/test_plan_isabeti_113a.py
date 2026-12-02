"""MOT-BAS-113a: plan isabeti — `dosyalar::` (plan) ile gerçek commit dosyaları kıyası, düşükse ders."""

from types import SimpleNamespace
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import dosya_tahmin as dt


def _m(kod: str, dosyalar: str, kutu: str = "x") -> SimpleNamespace:
    return SimpleNamespace(kod=kod, kutu=kutu, yaprak=True, alanlar={"dosyalar": [dosyalar]} if dosyalar else {})


def _h(*maddeler: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(maddeler={m.kod: m for m in maddeler})


def _g(dosyalar: dict[str, set[str]]) -> dt.Gecmis:
    return dt.Gecmis(dosyalar=dosyalar, ilk={k: 0 for k in dosyalar})


class PlanIsabetiTesti(KasaTesti):
    def _olc(self, h: SimpleNamespace, g: dt.Gecmis) -> dict:
        with mock.patch.object(dt, "gecmis_oku", return_value=g):
            return dt.plan_isabeti(self.ayar, h)  # type: ignore[arg-type]

    def test_kapsama_isabet_ve_tests_haric(self) -> None:
        h = _h(_m("A-B-1", "src/a.py, src/b.py, tests/t.py"))
        r = self._olc(h, _g({"A-B-1": {"src/a.py", "src/c.py", "tests/t.py"}}))
        self.assertEqual(r["madde"], 1)
        s = r["maddeler"][0]
        self.assertEqual((s["kapsama"], s["isabet"]), (0.5, 0.5))
        self.assertEqual((s["eksik"], s["fazla"]), (["src/c.py"], ["src/b.py"]))
        self.assertEqual(r["dusuk"], [])  # 0.5 eşik altı değil

    def test_acik_listesiz_ya_da_commitsiz_sayilmaz(self) -> None:
        h = _h(_m("A-B-1", "src/a.py", kutu=" "), _m("A-B-2", ""), _m("A-B-3", "src/a.py"))
        r = self._olc(h, _g({"A-B-1": {"src/a.py"}, "A-B-2": {"src/a.py"}}))
        self.assertEqual(r["madde"], 0)
        self.assertIn("biten madde yok", dt.isabet_metni(r))

    def test_dusuk_isabet_ders_gerekli_ve_yazilir(self) -> None:
        maddeler = [_m(f"A-B-{i}", "src/plan.py") for i in range(dt.ISABET_EN_AZ)]
        g = _g({m.kod: {"src/gercek.py", "src/cli.py"} for m in maddeler})
        r = self._olc(_h(*maddeler), g)
        self.assertTrue(r["ders_gerekli"])
        self.assertEqual(len(r["dusuk"]), dt.ISABET_EN_AZ)
        self.assertIn("ders önerilir", dt.isabet_metni(r))
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n', encoding="utf-8", newline="\n"
        )
        ad = dt.isabet_dersi(self.ayar, r)
        self.assertIsNotNone(ad)
        metin = (self.kok / "yol-haritasi" / "hafiza" / str(ad)).read_text(encoding="utf-8")
        self.assertIn("kapsama medyanı 0.0", metin)
        self.assertIsNone(dt.isabet_dersi(self.ayar, r))  # ikinci kez üstüne yazılmaz

    def test_az_madde_ya_da_yuksek_isabet_ders_yok(self) -> None:
        az = [_m("A-B-1", "src/plan.py")]
        self.assertFalse(self._olc(_h(*az), _g({"A-B-1": {"src/x.py"}}))["ders_gerekli"])
        iyi = [_m(f"A-B-{i}", "src/a.py") for i in range(dt.ISABET_EN_AZ)]
        r = self._olc(_h(*iyi), _g({m.kod: {"src/a.py"} for m in iyi}))
        self.assertFalse(r["ders_gerekli"])
        self.assertIsNone(dt.isabet_dersi(self.ayar, r))
        self.assertEqual(r["kapsama_medyan"], 1.0)

    def test_olc_ciktisi_isabet_satirini_tasir(self) -> None:
        with (
            mock.patch.object(dt, "olc", return_value={"madde": 0}),
            mock.patch.object(dt, "plan_isabeti", return_value={"madde": 0}),
        ):
            self.assertIn("plan isabeti", dt.calistir(self.ayar, False, True))
