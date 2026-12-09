"""EKO-KSF-31: kişi tıklamadan çalışan eklenti komutları bir izin listesiyle sınırlıdır.

Sınama ortamında `calistir` vermeyen testler gerçek motoru koşar; yeni bir otomatik eylem yan etkili komut
çağırırsa gerçek depoya dokunur. Bütün otomatik tetikler (zamanlayıcı, dosya / git izleyicisi, pencere odağı,
panel ve kenar görünümü) burada ateşlenir; listede olmayan komut testi düşürür.
"""

import json
import tempfile
import unittest
from pathlib import Path

from tests.test_eklenti_bant_islem import EXT, NODE, node, surum

# `uret` yalnız verilen kökün türetilmiş dosyalarını yazar; `operasyon` (Canlı koşu modeli) yalnız okur. Kontrolü
# (`operasyon kontrol`) ayrı sayılır: kendiliğinden çağrılırsa test düşer.
OKUYAN = {"surum", "uret", "proje", "eko", "operasyon"}

BETIK = r"""
let kuyruk=[],no=0;const kur=(f)=>{kuyruk.push({id:++no,f});return{id:no,unref(){}}};
const sil=(z)=>{kuyruk=kuyruk.filter(x=>!z||x.id!==z.id)};
global.setTimeout=global.setInterval=kur;global.clearTimeout=global.clearInterval=sil;
const bosalt=()=>{for(let tur=0;tur<10&&kuyruk.length;tur++){const is_=kuyruk;kuyruk=[];is_.forEach(x=>x.f())}};
const ext=require(process.argv[1]);const s=JSON.parse(process.argv[2]);const cagri=[],izleyici=[],odak=[],kom={};let kenar=null;
const web=()=>({set html(v){},postMessage(){},onDidReceiveMessage(){},asWebviewUri:(u)=>u,cspSource:""});
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:s.kok}}],getConfiguration:()=>({get:()=>undefined}),
  createFileSystemWatcher:()=>{const ekle=(f)=>{izleyici.push(f)};
    return{onDidChange:ekle,onDidCreate:ekle,onDidDelete:ekle,dispose(){}}}},
RelativePattern:function(){},StatusBarAlignment:{Left:1},ViewColumn:{Beside:2},Uri:{file:(x)=>x,joinPath:(x)=>x},
window:{createStatusBarItem:()=>({show(){},hide(){}}),showWarningMessage(){},showInformationMessage(){},setStatusBarMessage(){},
  onDidChangeWindowState:(f)=>{odak.push(f);return{dispose(){}}},
  registerWebviewViewProvider:(a,p)=>{kenar=p;return{dispose(){}}},
  createWebviewPanel:()=>({reveal(){},onDidDispose(){},onDidChangeViewState(){},webview:web()})},
commands:{registerCommand:(a,f)=>{kom[a]=f;return{dispose(){}}},executeCommand(){}}};
if(s.kip)vscode.ExtensionMode={Production:1,Development:2,Test:3};
const calistir=(k,a,cb)=>{const i=a.indexOf("yolharitasi")+1;
const j=a[i]==="--kok"?i+2:i;const op=a[j]==="operasyon"&&a[j+1]==="kontrol";
cagri.push(a[j]+(op?" kontrol":""));
  cb(null,a.includes("surum")?s.surum:"","")};
ext.activate({subscriptions:[],extensionMode:s.kip,workspaceState:{get(){},update(){}}},vscode,calistir);
bosalt();
kom["yh.haritayiAc"]();
if(kenar)kenar.resolveWebviewView({webview:web(),visible:true,onDidDispose(){},onDidChangeVisibility(){}});
odak.forEach(f=>f({focused:true}));
izleyici.forEach(f=>f({fsPath:s.kok+"/yol-haritasi/a.md"}));
bosalt();
process.stdout.write(JSON.stringify({cagri,izleyici:izleyici.length,odak:odak.length,kenar:!!kenar}));
"""


@unittest.skipUnless(NODE, "node yok")
class OtomatikKomutTest(unittest.TestCase):
    def kos(self, kip: int | None) -> dict:
        with tempfile.TemporaryDirectory() as t:
            durum = Path(t) / "yol-haritasi" / "_durum"
            durum.mkdir(parents=True)
            (durum / "harita.json").write_text("{}", encoding="utf-8")
            return json.loads(node(BETIK, str(EXT), json.dumps({"kok": t, "kip": kip, "surum": surum(0)})))

    def test_sinama_ve_gelistirme_ortaminda_yalniz_okuyan_komut(self) -> None:
        for kip in (None, 2, 3):  # None: ExtensionMode vermeyen sahte ortam (öteki testler)
            with self.subTest(kip=kip):
                o = self.kos(kip)
                self.assertTrue(o["izleyici"] and o["odak"] and o["kenar"], o)  # tetikler gerçekten bağlandı
                self.assertIn("surum", o["cagri"])
                self.assertEqual(set(o["cagri"]) - OKUYAN, set(), "kendiliğinden yan etkili komut: Production kapısı koy")

    def test_kurulu_eklentide_ek_olarak_yalniz_guncelle(self) -> None:
        self.assertEqual(set(self.kos(1)["cagri"]) - OKUYAN, {"guncelle"})


if __name__ == "__main__":
    unittest.main()
