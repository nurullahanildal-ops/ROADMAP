"""Yol şeritleri ve ayrıntı çekmecesi (harita/kokpit.js): MOT-HRT-2b."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

VERI = {
    "pano": {"simdi": {"kod": "B-1", "baslik": "x"}},
    "yol": [
        {"kod": "A-1", "baslik": "Bitmiş <i>", "durum": "x", "ust": "", "alan": "Dal A"},
        {"kod": "A-1a", "baslik": "alt", "durum": "x", "ust": "A-1", "alan": "Dal A"},
        {"kod": "B-1", "baslik": "Sürüyor", "durum": "/", "ust": "", "alan": "Dal B"},
        {"kod": "B-1a", "baslik": "yaprak", "durum": "x", "ust": "B-1", "alan": "Dal B"},
        {"kod": "B-1b", "baslik": "yaprak2", "durum": " ", "ust": "B-1", "alan": "Dal B"},
    ],
    "ayrinti": {"B-1b": {"kabul": "çalışır", "kanit": "test 3/3", "bagimli": ["B-1a"], "kararlar": ["K-1"]}},
}


def js(islev: str, *argler: object) -> str:
    kod = (
        "const m=require(process.argv[1]);const a=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        f"process.stdout.write(m.{islev}(...a))"
    )
    r = subprocess.run(
        [NODE or "node", "-e", kod, str(JS)], input=json.dumps(list(argler)), capture_output=True, encoding="utf-8"
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class YolTest(unittest.TestCase):
    def test_seritler_ilerleme_burada(self) -> None:
        h = js("yolHtml", VERI)
        self.assertEqual(h.count('<details class="serit'), 2)
        self.assertIn("1/2 · %50", h)
        self.assertEqual(h.count("Buradasın"), 1)

    def test_biten_dal_katli_digeri_acik(self) -> None:
        a, b = js("yolHtml", VERI).split("<details")[1:]
        self.assertIn('class="serit biten">', a)
        self.assertNotIn(" open", a.split("<summary>")[0])
        self.assertIn(" open", b.split("<summary>")[0])

    def test_kacis_ve_tiklanir(self) -> None:
        h = js("yolHtml", VERI)
        self.assertIn("Bitmiş &lt;i&gt;", h)
        self.assertIn('data-kod="B-1b"', h)

    def test_cekmece(self) -> None:
        h = js("cekmeceHtml", VERI, "B-1b")
        for p in ("çalışır", "test 3/3", "B-1a", "K-1", "Kapat"):
            self.assertIn(p, h)
        self.assertEqual(js("cekmeceHtml", VERI, "yok"), "")

    def test_cekmece_kabul_tik_ve_vscode(self) -> None:
        veri = {**VERI, "ayrinti": {"A-1": {"kabul": "bir; iki", "dersler": ["D-1"]}, "B-1b": {"kabul": "x; y; z"}}}
        bitmis = js("cekmeceHtml", veri, "A-1")
        self.assertEqual(bitmis.count("checked"), 2)
        self.assertIn("VS Code&#39;da aç", bitmis.replace("'", "&#39;"))
        self.assertIn("geçmiş", bitmis)
        self.assertIn('data-tur="ders"', bitmis)
        acik = js("cekmeceHtml", veri, "B-1b")
        self.assertEqual(acik.count('type="checkbox"'), 3)
        self.assertNotIn("checked", acik)

    def test_bos_veri(self) -> None:
        self.assertIn("Yol verisi yok", js("yolHtml", {}))

    def test_gercek_harita_json(self) -> None:
        y = KOK / "yol-haritasi" / "_durum" / "harita.json"
        if not y.is_file():
            self.skipTest("harita.json yok")
        self.assertIn("serit", js("yolHtml", json.loads(y.read_text(encoding="utf-8"))))


if __name__ == "__main__":
    unittest.main()
