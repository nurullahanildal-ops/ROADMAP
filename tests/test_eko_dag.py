"""EKO-VRZ-7b: üst iş DAG'ı."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))

from tests.ornek import elle_yaz
from yolharitasi import dogrula, islem, kurulum, sira
from yolharitasi.ayar import yukle
from yolharitasi.bicim import Madde
from yolharitasi.eko import dag, sirket
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata


def _alan(kok: Path, kod: str, basliklar: list[str]) -> None:
    satirlar = ["---", "tur: alan", f"kod: {kod}", "---", f"# {kod}", ""]
    for i, b in enumerate(basliklar, 1):
        k = f"{kod.lower()}-{i}"
        satirlar.append(f"- [ ] **{i}** {b} [id:: {k}] ^{k}")
    elle_yaz(yukle(kok).harita / "alanlar" / f"{kod}.md", satirlar)


class UstIsDagi(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.depo = Path(tmp.name).resolve()
        sirket.ac(self.depo)
        self.kok = sirket.dizin(self.depo)
        _alan(self.kok, "SR-IS", ["Cihaz", "Öteki"])
        self.projeler = {}
        for ad, kod in (("devre", "DV"), ("bicim", "BC")):
            kok = self.depo / "projeler" / ad
            kok.mkdir()
            kurulum.init(kok, ad=ad, kod=kod, sablon="yazilim")
            _alan(kok, f"{kod}-IS", ["Var olan"])
            self.projeler[ad] = kok
        self.ayar = yukle(self.kok)
        self.plan = [
            dag.Dal("kart", "devre", "DV-IS", "Kart tasarla"),
            dag.Dal("kutu", "bicim", "BC-IS", "Kutu çiz"),
            dag.Dal("yerlesim", "devre", "DV-IS", "Yerleşim yap", ("kart",)),
            dag.Dal("montaj", "bicim", "BC-IS", "Montaj dene", ("kutu", "yerlesim")),
        ]

    def _harita(self, proje: str) -> Harita:
        return Harita.yukle(yukle(self.projeler[proje]))

    def _madde(self, alt: sirket.Alt) -> Madde:
        return self._harita(alt.proje).madde(alt.kimlik)

    def _hazir(self, proje: str) -> set[str]:
        h = self._harita(proje)
        return {m.baslik for m in sira.sirala(h)}

    def _bitir(self, alt: sirket.Alt) -> None:
        ayar = yukle(self.projeler[alt.proje])
        islem._kutu(ayar, alt.kimlik, "x")

    def test_alt_isler_proje_haritalarinda_acilir_ve_baglanir(self) -> None:
        acilan = dag.ac(self.ayar, "SR-IS-1", self.plan)
        self.assertEqual(set(acilan), {"kart", "kutu", "yerlesim", "montaj"})
        self.assertEqual(self._madde(acilan["kart"]).baslik, "Kart tasarla")
        b = sirket.baglar(Harita.yukle(self.ayar))
        self.assertEqual(set(b.altlar("SR-IS-1")), set(acilan.values()))
        self.assertEqual(sirket.ilerleme(Harita.yukle(self.ayar), "SR-IS-1").toplam, 4)

    def test_bagimsiz_dallar_hazir_bagimli_dallar_bekler(self) -> None:
        acilan = dag.ac(self.ayar, "SR-IS-1", self.plan)
        self.assertIn("Kart tasarla", self._hazir("devre"))
        self.assertIn("Kutu çiz", self._hazir("bicim"))
        self.assertNotIn("Yerleşim yap", self._hazir("devre"))
        self.assertNotIn("Montaj dene", self._hazir("bicim"))
        self.assertEqual(self._madde(acilan["yerlesim"]).bagimli, [acilan["kart"].kimlik])
        montaj = self._madde(acilan["montaj"])
        self.assertEqual(montaj.kutu, "!")
        self.assertEqual(montaj.deger("bekle"), acilan["yerlesim"].metin())
        self.assertEqual(montaj.bagimli, [acilan["kutu"].kimlik])

    def test_ilerlet_yalniz_beklenen_bitince_acar(self) -> None:
        acilan = dag.ac(self.ayar, "SR-IS-1", self.plan)
        self.assertEqual(dag.ilerlet(self.ayar, "SR-IS-1"), [])
        for ad in ("kart", "kutu", "yerlesim"):
            self._bitir(acilan[ad])
        self.assertEqual(dag.ilerlet(self.ayar, "SR-IS-1"), [acilan["montaj"]])
        montaj = self._madde(acilan["montaj"])
        self.assertEqual((montaj.kutu, montaj.deger("bekle")), (" ", None))
        self.assertIn("Montaj dene", self._hazir("bicim"))

    def test_baska_nedenle_engelli_is_acilmaz(self) -> None:
        acilan = dag.ac(self.ayar, "SR-IS-1", self.plan)
        ayar = yukle(self.projeler["devre"])
        islem._kutu(ayar, acilan["kart"].kimlik, "!")
        islem._alan(ayar, acilan["kart"].kimlik, "bekle", "tedarikçi cevabı")
        self.assertEqual(dag.ilerlet(self.ayar, "SR-IS-1"), [])
        self.assertEqual(self._madde(acilan["kart"]).kutu, "!")

    def test_yeniden_calistirmak_kopya_acmaz(self) -> None:
        ilk = dag.ac(self.ayar, "SR-IS-1", self.plan)
        once = {p: len(self._harita(p).maddeler) for p in self.projeler}
        self.assertEqual(dag.ac(self.ayar, "SR-IS-1", self.plan), ilk)
        self.assertEqual({p: len(self._harita(p).maddeler) for p in self.projeler}, once)

    def test_her_alt_isin_tek_sahibi(self) -> None:
        ilk = dag.ac(self.ayar, "SR-IS-1", self.plan[:2])
        ikinci = dag.ac(self.ayar, "SR-IS-2", self.plan[:2])
        self.assertFalse(set(ilk.values()) & set(ikinci.values()))

    def test_projeler_gecerli_kalir(self) -> None:
        dag.ac(self.ayar, "SR-IS-1", self.plan)
        for kok in self.projeler.values():
            bulgular = [str(b) for b in dogrula.dogrula(yukle(kok))]
            self.assertEqual([b for b in bulgular if "engel" in b or "bilinmeyen" in b], [])

    def test_bozuk_planda_hicbir_sey_yazilmaz(self) -> None:
        kart = self.plan[0]
        bozuklar = {
            "bos": [],
            "ayni ad": [kart, kart],
            "olmayan dal": [kart, dag.Dal("b", "bicim", "BC-IS", "B", ("yok",))],
            "dongu": [kart, dag.Dal("a", "devre", "DV-IS", "A", ("b",)), dag.Dal("b", "bicim", "BC-IS", "B", ("a",))],
            "olmayan proje": [kart, dag.Dal("b", "yok", "BC-IS", "B")],
            "olmayan alan": [kart, dag.Dal("b", "bicim", "YOK-IS", "B")],
            "bos baslik": [kart, dag.Dal("b", "bicim", "BC-IS", "  ")],
            "ayni baslik": [kart, dag.Dal("b", "devre", "DV-IS", "Kart  tasarla")],
            "depo disi": [kart, dag.Dal("b", "..", "BC-IS", "B")],
        }
        for ad, plan in bozuklar.items():
            with self.subTest(ad), self.assertRaises(YhHata):
                dag.ac(self.ayar, "SR-IS-1", plan)
        self.assertEqual(len(self._harita("devre").maddeler), 1)
        self.assertEqual(sirket.baglar(Harita.yukle(self.ayar)).altlar("SR-IS-1"), ())


if __name__ == "__main__":
    unittest.main()
