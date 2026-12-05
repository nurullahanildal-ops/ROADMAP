# ruff: noqa: E501
"""Eklenti sürüm uyarısı (EKL-KUR-9b): durum çubuğu ve kenar paneli `yh surum --json` verisini gösterir,
Güncelle `yh guncelle` çalıştırır; yh projesi olmayan klasörde de çalışır."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

EXT = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")

# Sahte VS Code: durum çubuğu, kenar görünümü ve komutlar; `yh` çağrıları kaydedilir, çıktısı argv'den gelir.
BETIK = r"""
const ext=require(process.argv[1]);const kok=process.argv[2];const s=JSON.parse(process.argv[3]);
const cagri=[],uyari=[],bilgi=[],komut={},html=[];let kenarTut=null;
const sb={text:"",show(){sb.gorunur=true},hide(){sb.gorunur=false}};
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:kok}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}}),getConfiguration:()=>({get:()=>undefined})},
RelativePattern:function(){},StatusBarAlignment:{Left:1},ViewColumn:{Beside:2},Uri:{file:(x)=>x},
window:{createStatusBarItem:()=>sb,showWarningMessage(m){uyari.push(m)},showInformationMessage(m){bilgi.push(m)},
  registerWebviewViewProvider:(i,p)=>{p.resolveWebviewView({webview:{set html(v){html.push(v)},options:{},postMessage(x){if(x.govde)html.push(x.govde)},onDidReceiveMessage:(f)=>{kenarTut=f}}});return{dispose(){}}}},
commands:{registerCommand:(a,f)=>{komut[a]=f;return{dispose(){}}},executeCommand(){}}};
const calistir=(k,a,cb)=>{cagri.push(a.slice(3));const i=a[3];
  if(i==="surum")cb(s.surumHata?new Error("x"):null,s.surum||"","");
  else if(i==="guncelle")cb(s.guncelleHata?new Error("x"):null,s.guncelle||"","");
  else cb(null,"[]","")};
const abone=[];ext.activate({subscriptions:abone},vscode,calistir);
setTimeout(()=>{const once={metin:sb.text,komut:sb.command,ipucu:sb.tooltip,html:html[html.length-1]};
  if(s.tikla==="cubuk")komut[sb.command]();if(s.tikla==="kenar")kenarTut({komut:"guncelle"});
  setTimeout(()=>{process.stdout.write(JSON.stringify({once,cagri:cagri.filter(c=>c[0]!=="proje"),uyari,bilgi}));abone.forEach(x=>x.dispose&&x.dispose())},300)},1900);
"""


def surum(eski: bool) -> str:
    durum = "eski" if eski else "guncel"
    return json.dumps({"motor": {}, "eski": eski, "katmanlar": {
        "depo": {"durum": durum, "ayrinti": "geride 3 <b>", "yap": ""},
        "vsix": {"durum": "guncel", "ayrinti": "yh.yh-harita-0.1.0", "yap": ""}}})


@unittest.skipUnless(NODE, "node yok")
class EklentiSurumTest(unittest.TestCase):
    def kos(self, **senaryo: object) -> dict:
        with tempfile.TemporaryDirectory() as t:  # boş klasör: yh projesi değil
            r = subprocess.run([NODE or "node", "-e", BETIK, str(EXT), t, json.dumps(senaryo)],
                               capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_eskiyse_cubuk_ve_panel_ayni_veriyi_gosterir(self) -> None:
        r = self.kos(surum=surum(True))
        self.assertIn(["surum", "--json"], r["cagri"])
        self.assertIn("⚠ yh eski", r["once"]["metin"])
        self.assertEqual(r["once"]["komut"], "yh.eklentiyiGuncelle")
        self.assertIn("depo: geride 3", r["once"]["ipucu"])
        self.assertIn("geride 3 &lt;b&gt;", r["once"]["html"])
        self.assertIn('data-komut="guncelle"', r["once"]["html"])
        self.assertNotIn("yh.yh-harita-0.1.0", r["once"]["html"])

    def test_guncelse_uyari_yok(self) -> None:
        r = self.kos(surum=surum(False))
        self.assertNotIn("eski", r["once"]["metin"])
        self.assertEqual(r["once"]["komut"], "yh.haritayiAc")
        self.assertNotIn('data-komut="guncelle"', r["once"]["html"])

    def test_cubuk_ve_panel_dugmesi_yh_guncelle_calistirir(self) -> None:
        for yer in ("cubuk", "kenar"):
            r = self.kos(surum=surum(True), tikla=yer)
            self.assertEqual(r["cagri"], [["surum", "--json"], ["guncelle"], ["surum", "--json"]], yer)
            self.assertTrue(any("güncellendi" in m for m in r["bilgi"]))

    def test_guncelle_durursa_neden_soylenir(self) -> None:
        r = self.kos(surum=surum(True), tikla="cubuk", guncelleHata=True, guncelle="depo: durdu (kirli ağaç)")
        self.assertTrue(any("kirli ağaç" in m for m in r["uyari"]))
        self.assertEqual(r["bilgi"], [])

    def test_surum_calismazsa_sessiz(self) -> None:
        r = self.kos(surumHata=True)
        self.assertNotIn("eski", r["once"]["metin"])
        self.assertEqual(r["uyari"], [])


if __name__ == "__main__":
    unittest.main()
