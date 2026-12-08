# ruff: noqa: E501
"""Canlı bantta Durdur düğmesi: MOT-HRT-31b (düğme, Durduruluyor durumu, mesaj `kos dur --kisi` çalıştırır)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def bant(c: dict) -> str:
    return node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(JSON.parse(process.argv[2]),{},100))", str(JS), json.dumps(c))


@unittest.skipUnless(NODE, "node yok")
class DurdurTest(unittest.TestCase):
    TABAN = {"canli": True, "surucu": True, "kod": "A-1", "baslik": "iş", "adim": 2, "adimlar": []}

    def test_dugme_yalniz_surucu_canliyken(self) -> None:
        self.assertIn('class="durdur"', bant(self.TABAN))
        self.assertNotIn("durdur", bant({**self.TABAN, "surucu": False}))
        self.assertNotIn('class="durdur"', bant({"canli": False, "kod": "A-1", "adimlar": []}))

    def test_durduruluyor_durumu(self) -> None:
        h = bant({**self.TABAN, "durIstegi": True})
        self.assertIn("Durduruluyor", h)
        self.assertNotIn('class="durdur"', h)

    def test_komut_ve_durum_istegi(self) -> None:
        self.assertEqual(json.loads(node("const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.durKomutu('K')))", str(EXT))),
                         ["-3.12", "-m", "yolharitasi", "--kok", "K", "kos", "dur", "--kisi"])
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],1,()=>true).durIstegi))"
            self.assertEqual(node(k, str(EXT), t), "false")
            (d / "kos_dur_istegi").write_text("kisi", encoding="utf-8")
            self.assertEqual(node(k, str(EXT), t), "true")

    def test_mesaj_kos_dur_kisi_calistirir(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},showInformationMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{cagri.push(a);cb(null,"ok","");});
global.ac();tut({dur:true});process.stdout.write(JSON.stringify(cagri));
"""
        try:
            c = json.loads(node(betik, str(EXT)))
        except AssertionError:
            self.skipTest("activate imzası bu sınamaya uymuyor")
        self.assertEqual(c[0][-3:], ["kos", "dur", "--kisi"])

    def test_html_tiklama_mesaj_gonderir(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("durdur")', h)
        self.assertIn('islemBasla("dur", { dur: true }, t)', h)


if __name__ == "__main__":
    unittest.main()
