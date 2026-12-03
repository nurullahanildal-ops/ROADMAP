# ruff: noqa: E501
"""Panel Claude'a sor düğmeleri: MOT-KOS-37e (sorun, soru, hata satırı; eklenti `yh iste`; istek durumu satırda)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri
from yolharitasi.harita import Harita

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(kod: str, *arg: str, girdi: str = "") -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], input=girdi, capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def kokpit(v: dict) -> str:
    return node("const {kokpitHtml}=require(process.argv[1]);process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))


VERI = {
    "pano": {"kisiden": {"sayi": 1, "kapilar": [], "onden": [], "sorular": [{"kod": "A-2", "baslik": "b", "soru": "Hangisi?", "secenek": ["a"], "oneri": "a"}]}},
    "sorunlar": {"acik": [{"id": "S-1", "baslik": "Bir sorun"}], "reddedilen": [{"madde": {"kod": "A-5", "baslik": "x"}, "neden": "kanıt yok"}], "dersler": []},
    "istekler": [],
}


@unittest.skipUnless(NODE, "node yok")
class DugmeTest(unittest.TestCase):
    def test_uc_kartta_dugme(self) -> None:
        h = kokpit(VERI)
        self.assertIn('class="iste" data-tur="sorun" data-hedef="S-1"', h)
        self.assertIn('class="iste" data-tur="soru" data-hedef="A-2"', h)
        self.assertIn('class="iste" data-tur="hata" data-hedef="A-5"', h)

    def test_istek_durumu_satirda_acik_istekte_dugme_yok(self) -> None:
        v = json.loads(json.dumps(VERI))
        v["istekler"] = [{"id": "I-0001", "tur": "sorun", "hedef": "s-1", "durum": "yapılıyor", "madde": "ABC-1"},
                         {"id": "I-0002", "tur": "hata", "hedef": "A-5", "durum": "çözüldü", "madde": "ABC-2"}]
        h = kokpit(v)
        self.assertIn("istek I-0001: yapılıyor (ABC-1)", h)
        self.assertNotIn('data-tur="sorun" data-hedef="S-1"', h)
        self.assertIn("istek I-0002: çözüldü", h)
        self.assertIn('data-tur="hata" data-hedef="A-5"', h)  # çözülen istek yeniden istenebilir

    def test_istek_alani_olmayan_veri_dugmeyi_dusurmez(self) -> None:
        v = {k: x for k, x in VERI.items() if k != "istekler"}
        self.assertIn('data-tur="sorun"', kokpit(v))

    def test_komut(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.isteKomutu('C:/x',JSON.parse(process.argv[2]))))"
        a = json.loads(node(k, str(EXT), json.dumps({"tur": "hata", "hedef": "A-5"})))
        self.assertEqual(a, ["-3.12", "-m", "yolharitasi", "--kok", "C:/x", "iste", "hata", "A-5"])
        for kotu in ({"tur": "x", "hedef": "A"}, {"tur": "sorun", "hedef": ""}, {"tur": "sorun", "hedef": "--yeni"}, None):
            self.assertIsNone(json.loads(node(k, str(EXT), json.dumps(kotu))))

    def test_panel_mesaji_yh_iste_cagirir(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
ext.activate({subscriptions:[]},vscode,(k,args,cb)=>{cagri.push(args);cb(null,"","");});
vscode.ac();tut({iste:{tur:"sorun",hedef:"S-1"}});tut({iste:{tur:"zz",hedef:"S-1"}});
console.log(JSON.stringify(cagri));"""
        o = json.loads(node(betik, str(EXT)))
        self.assertEqual(len(o), 2)
        self.assertEqual(o[0][-3:], ["iste", "sorun", "S-1"])
        self.assertEqual(o[1][-1], "uret")  # istekten sonra harita yenilenir; geçersiz tür komut çağırmaz

    def test_sayfa_tiklamayi_postaya_cevirir(self) -> None:
        s = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("iste")', s)
        self.assertIn("postMessage({ iste:", s)


class VeriTest(KasaTesti):
    def test_yh_iste_panel_verisini_yeniler(self) -> None:
        kod = cli.main(["--kok", str(self.kok), "iste", "hata", "BE-SES-1"])
        self.assertEqual(kod, 0)
        v = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual([(i["tur"], i["hedef"], i["durum"]) for i in v["istekler"]], [("hata", "BE-SES-1", "kuyrukta")])
        self.assertIsNotNone(Harita.yukle(self.ayar))


if __name__ == "__main__":
    unittest.main()
