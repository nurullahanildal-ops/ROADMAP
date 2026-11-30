# ruff: noqa: E501
"""Harita otomatik yenile, üst çubuk ve kenar kokpitte Yenile, boş panelin uyuması."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
PAKET = KOK / "eklenti" / "yh-harita" / "package.json"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class OtoYenileTest(unittest.TestCase):
    def test_durum_dizini_yok_sayilir_bekleme_ve_soguma(self) -> None:
        betik = r"""
const e=require(process.argv[1]);let n=0,t=0;const saat=()=>t;
const tet=e.otoYenileci((cb)=>{n++;cb();},5,1000,saat);
const r=[tet('C:\\p\\yol-haritasi\\_durum\\harita.json'),tet('/p/yol-haritasi/_durum/x.md'),tet('C:\\p\\yol-haritasi\\a.md'),tet('C:\\p\\yol-haritasi\\b.md')];
setTimeout(()=>{r.push(n);r.push(tet('C:\\p\\yol-haritasi\\SIMDI.md'));t=2000;r.push(tet('C:\\p\\yol-haritasi\\c.md'));
setTimeout(()=>{r.push(n);process.stdout.write(JSON.stringify(r));},30);},30);
"""
        self.assertEqual(json.loads(node(betik, str(EXT))), [False, False, True, True, 1, False, True, 2])

    def test_ayar_ve_komut_pakette(self) -> None:
        p = json.loads(PAKET.read_text(encoding="utf-8"))
        self.assertTrue(p["contributes"]["configuration"]["properties"]["yh.otomatikYenile"]["default"])
        self.assertIn("yh.yenile", [c["command"] for c in p["contributes"]["commands"]])

    def test_kenar_yenile_dugmesi(self) -> None:
        h = node("const e=require(process.argv[1]);process.stdout.write(e.kenarSayfa({pano:{}},{nonce:'N',cspSource:''},null))", str(EXT))
        self.assertIn('id="yenile"', h)
        self.assertIn("komut:'yenile'", h)

    def test_ust_cubukta_yenile_ve_sifir_anahtar(self) -> None:
        v = {"serit": {"renkler": [{"kod": "tamam", "ad": "Tamamlanan", "sayi": 3}, {"kod": "engelli", "ad": "Engelli", "sayi": 0}]}}
        h = node("const k=require(process.argv[1]);process.stdout.write(k.ustSerit(JSON.parse(process.argv[2]),{}))", str(JS), json.dumps(v))
        self.assertIn('class="yenile ust-yenile"', h)
        self.assertIn('class="guncel sade"', h)
        self.assertIn('class="renk r-engelli sifir"', h)
        self.assertIn('class="renk r-tamam"', h)

    def test_sayfa_uyku_ve_esc(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        for parca in ("function uykuUygula", ".pano>.panel.uyku{display:none}", 'e.key !== "Escape"', "prefers-reduced-motion:reduce"):
            self.assertIn(parca, h)


if __name__ == "__main__":
    unittest.main()
