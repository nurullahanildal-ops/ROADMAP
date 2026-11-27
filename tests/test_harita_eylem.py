# ruff: noqa: E501
"""Kokpit Sürdür / İncele düğmeleri: MOT-HRT-13h (tıklama eklentiye gider, terminal açılır; Onayla / Reddet 3e yolunda)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class EylemTest(unittest.TestCase):
    def test_komut_dogrulama(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.eylemKomutu(JSON.parse(process.argv[2]))))"

        def f(c: object) -> object:
            return json.loads(node(k, str(EXT), json.dumps(c)))
        self.assertEqual(f({"ad": "surdur", "komut": "/yh A-2"}), {"metin": 'claude "/yh A-2"', "calistir": False})
        self.assertEqual(f({"ad": "surdur", "komut": "/yh"}), {"metin": 'claude "/yh"', "calistir": False})
        self.assertEqual(f({"ad": "incele", "komut": "yh/gece-2026-11-27"}), {"metin": "git log --stat main..yh/gece-2026-11-27", "calistir": True})
        for kotu in ({"ad": "surdur", "komut": "/yh A; rm -x"}, {"ad": "incele", "komut": "main; x"}, {"ad": "incele", "komut": "yh/gece-a b"}, {"ad": "x", "komut": "/yh"}, None):
            self.assertIsNone(f(kotu))

    def test_panel_mesaji_terminal_acar(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const gonder=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createTerminal:(o)=>({show(){},sendText:(m,c)=>gonder.push([o.cwd,m,c])}),
createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
ext.activate({subscriptions:[]},vscode,()=>{});
vscode.ac();tut({eylem:{ad:"surdur",komut:"/yh A-2"}});tut({eylem:{ad:"incele",komut:"yh/gece-1"}});tut({eylem:{ad:"surdur",komut:"x; y"}});
console.log(JSON.stringify(gonder));"""
        o = json.loads(node(betik, str(EXT)))
        self.assertEqual(o, [["K", 'claude "/yh A-2"', False], ["K", "git log --stat main..yh/gece-1", True]])

    def test_sayfa_eylem_tiklamasini_postaya_cevirir(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("eylem")', h)
        self.assertIn("postMessage({ eylem:", h)


if __name__ == "__main__":
    unittest.main()
