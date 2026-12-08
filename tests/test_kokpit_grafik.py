"""EKO-KPT-4b: ekosistem grafiğinin verisi, süzgeci, bağlıları ve sorun etkisi."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"


def _m(kod: str, durum: str = " ", ust: str = "", baslik: str = "iş") -> dict:
    return {"kod": kod, "baslik": baslik, "durum": durum, "ust": ust, "alan": "Faz 1", "ana": "Eko"}


VERI = {
    "proje": "ana",
    "yol": [_m("A-1", "x"), _m("A-2", "!", baslik="<b>x</b>"), _m("A-3"), _m("A-4"), _m("A-4a", ust="A-4"), _m("A-5")],
    "ayrinti": {"A-2": {"bagimli": ["a-1"]}, "A-3": {"bagimli": ["a-2", "yok-1"]}, "A-4a": {"bagimli": ["a-3"]}},
    "motorlar": [{"ad": "Yan", "kurulu": True, "yuzde": 44}],
}


@unittest.skipUnless(shutil.which("node"), "node yok")
class EkosistemGrafigi(unittest.TestCase):
    def js(self, ifade: str, veri: dict = VERI):
        bas = f"const k=require({json.dumps(str(KOKPIT))});const v={json.dumps(veri)};"
        kod = bas + f"process.stdout.write(JSON.stringify({ifade}))"
        return json.loads(subprocess.run(["node", "-e", kod], capture_output=True, encoding="utf-8", check=True).stdout)

    def idler(self, durum: str) -> set[str]:
        return set(self.js(f"(k.grafikSec('{durum}',''),k.grafikOgeler(v).map(o=>o.data.id))"))

    def test_suzgec_ve_bilesik_gruplar(self) -> None:
        acik = self.idler("acik")
        self.assertNotIn("a-1", acik)
        self.assertTrue({"a-2", "a-5", "p:", "d:Eko", "a:Eko|Faz 1", "m:Yan"} <= acik)
        self.assertIn("a-1", self.idler("tum"))
        etki = self.idler("etki")
        self.assertNotIn("a-5", etki)
        self.assertNotIn("m:Yan", etki)

    def test_her_kenarin_iki_ucu_dugumdur(self) -> None:
        ogeler = self.js("k.grafikOgeler(v)")
        dugum = {o["data"]["id"] for o in ogeler if "source" not in o["data"]}
        for o in ogeler:
            if "source" in o["data"]:
                self.assertTrue({o["data"]["source"], o["data"]["target"]} <= dugum)
            elif "parent" in o["data"]:
                self.assertIn(o["data"]["parent"], dugum)

    def test_bagimli_sagda_durur(self) -> None:
        yer = {o["data"]["id"]: o["position"]["x"] for o in self.js("k.grafikOgeler(v)") if "position" in o}
        self.assertLess(yer["a-2"], yer["a-3"])

    def test_baglilar_zincirin_tamami(self) -> None:
        b = self.js("k.grafikBaglar(v,'a-3')")
        self.assertEqual({m["kod"] for m in b["once"]}, {"A-1", "A-2"})
        self.assertEqual({m["kod"] for m in b["sonra"]}, {"A-4a", "A-4"})

    def test_sorun_etkisi(self) -> None:
        d = {m["kod"]: m for m in self.js("k.grafikAg(v).dugumler")}
        self.assertTrue(d["A-2"]["sorun"])
        self.assertEqual({k for k, m in d.items() if m.get("etkilenen")}, {"A-3", "A-4a", "A-4"})

    def test_dongu_takilmaz(self) -> None:
        veri = {**VERI, "ayrinti": {"A-2": {"bagimli": ["a-3"]}, "A-3": {"bagimli": ["a-2"]}}}
        self.assertTrue(self.js("k.grafikOgeler(v).length", veri))

    def test_panel(self) -> None:
        h = self.js("k.grafikPanel(v)")
        for parca in ('class="grafdurum"', 'class="grafdal"', 'class="ekograf"', "1 sorunlu iş, onları bekleyen 3 iş"):
            self.assertIn(parca, h)
        self.assertNotIn("<b>x</b>", h)
        self.assertIn('data-panel="grafik" style', self.js("k.yerlesimHtml(v,{},null)"))
        self.assertEqual(self.js("k.grafikPanel(v)", {**VERI, "yol": []}), "")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("node"), "node yok")
class GrafikKutuphaneYukleme(unittest.TestCase):
    """Eski eklenti süreci cytoscape eklemeyince panel kütüphaneyi dockview betiğinin yanından aynı nonce ile yükler."""

    def calistir(self, dock_var: bool) -> dict:
        dock = "({nonce:'N1',getAttribute:(a)=>a==='src'?'https://w/media/vendor/dockview-core.min.js?v=12':null})"
        kod = (
            "const eklenen=[];let cagri=0;"
            "global.document={querySelector:()=>" + (dock if dock_var else "null")
            + ",addEventListener:()=>0,createElement:()=>({}),head:{appendChild:(s)=>eklenen.push(s)}};"
            f"const k=require({json.dumps(str(KOKPIT))});"
            "const r1=k.grafKutuphaneYukle(()=>cagri++);const r2=k.grafKutuphaneYukle(()=>cagri++);"
            "if(eklenen[0])eklenen[0].onload();"
            "process.stdout.write(JSON.stringify({r1,r2,sayi:eklenen.length,s:eklenen[0]||null,cagri}))"
        )
        return json.loads(subprocess.run(["node", "-e", kod], capture_output=True, encoding="utf-8", check=True).stdout)

    def test_dockview_yanindan_nonce_ile_bir_kez_yuklenir(self) -> None:
        r = self.calistir(True)
        self.assertEqual((r["r1"], r["r2"], r["sayi"], r["cagri"]), (True, True, 1, 2))
        self.assertEqual(r["s"]["src"], "https://w/media/vendor/cytoscape.min.js")
        self.assertEqual(r["s"]["nonce"], "N1")

    def test_dockview_yoksa_yuklemez(self) -> None:
        r = self.calistir(False)
        self.assertEqual((r["r1"], r["sayi"]), (False, 0))
