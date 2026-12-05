# ruff: noqa: E501
"""Kokpit hesap seçici: MOT-HRT-36c (tık = ara kayıt + CLAUDE_CONFIG_DIR + yeni terminal + /yh KOD hazır, Enter kişide)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
HTML = KOK / "harita" / "harita.html"
KOKPIT = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class HesapTest(unittest.TestCase):
    def test_etiket_ve_komut(self) -> None:
        k = r"""
const e=require(process.argv[1]);const L=[{etiket:".claude",dizin:"/ev/.claude"},{etiket:".claude-ikinci",dizin:"/ev/.claude-varez-ikinci"}];
const o={e1:e.hesapEtiketi("/ev/.claude-varez-ikinci"),e2:e.hesapEtiketi("/ev/.claude"),
 a:e.hesapKomutu("K",{ad:".claude-ikinci",kod:"MOT-HRT-36c"},L,"/ev"),b:e.hesapKomutu("K",{ad:".claude",kod:"X-1"},L,"/ev"),
 kotu:[e.hesapKomutu("K",{ad:".claude-ikinci",kod:"A; rm"},L,"/ev"),e.hesapKomutu("K",{ad:"yok",kod:"A-1"},L,"/ev"),e.hesapKomutu("K",null,L,"/ev")]};
process.stdout.write(JSON.stringify(o))"""
        o = json.loads(node(k, str(EXT)))
        self.assertEqual(o["e1"], ".claude-ikinci")
        self.assertEqual(o["e2"], ".claude")
        self.assertEqual(o["a"]["env"], {"CLAUDE_CONFIG_DIR": "/ev/.claude-varez-ikinci"})
        self.assertEqual(o["a"]["metin"], 'claude "/yh MOT-HRT-36c"')
        self.assertEqual(o["a"]["ara"][3:7], ["--kok", "K", "ara", "MOT-HRT-36c"])
        self.assertIn("--sirada", o["a"]["ara"])
        self.assertEqual(o["b"]["env"], {"CLAUDE_CONFIG_DIR": None})
        self.assertEqual(o["kotu"], [None, None, None])

    def test_tik_ara_kayit_sonra_terminal_enter_yok(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);const fs=require("fs"),os=require("os"),path=require("path");
const ev=fs.mkdtempSync(path.join(os.tmpdir(),"yhh-"));
for(const d of [".claude",".claude-x-ikinci"]){fs.mkdirSync(path.join(ev,d));fs.writeFileSync(path.join(ev,d,".credentials.json"),"{}");}
let tut=null;const sira=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],getConfiguration:()=>({get:()=>[path.join(ev,".claude"),path.join(ev,".claude-x-ikinci")]}),createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createTerminal:(o)=>({show(){},sendText:(m,c)=>sira.push(["terminal",o.env,m,c])}),
createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
ext.activate({subscriptions:[]},vscode,(k,a,cb)=>{sira.push(["ara",a.slice(5,8)]);cb(null,"","");});
vscode.ac();tut({hesap:{ad:".claude-ikinci",kod:"A-1"}});tut({hesap:{ad:"yok",kod:"A-1"}});
fs.rmSync(ev,{recursive:true,force:true});
console.log(JSON.stringify([sira,path.join(ev,".claude-x-ikinci")]));"""
        sira, dizin = json.loads(node(betik, str(EXT)))
        self.assertEqual(sira, [["ara", ["ara", "A-1", "hesap geçişi: .claude-ikinci hesabına geçildi"]], ["terminal", {"CLAUDE_CONFIG_DIR": dizin}, 'claude "/yh A-1"', False],
                                ["ara", ["uret"]]])  # terminal açıldıktan sonra harita yenilenir (ara kayıt panele gelsin)

    def test_sayfa_tiklamayi_postaya_cevirir(self) -> None:
        self.assertIn('classList.contains("hesapgec")', HTML.read_text(encoding="utf-8"))
        self.assertIn("postMessage({ hesap:", HTML.read_text(encoding="utf-8"))
        self.assertIn('class="hesapgec"', KOKPIT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
