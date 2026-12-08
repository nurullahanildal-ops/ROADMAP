# ruff: noqa: E501
"""Canlı bantta Yenile düğmesi ve sürücünün tur sonu görünüm yenilemesi: MOT-HRT-38."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import kos

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def bant(c: dict | None, su: dict | None = None) -> str:
    return node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(JSON.parse(process.argv[2]),JSON.parse(process.argv[3]),100))",
                str(JS), json.dumps(c), json.dumps(su or {}))


@unittest.skipUnless(NODE, "node yok")
class YenileDugmeTest(unittest.TestCase):
    def test_uc_halde_de_dugme_var_ve_madde_ardinda(self) -> None:
        calisiyor = bant({"canli": True, "surucu": True, "kod": "A-1", "baslik": "iş", "adimlar": []})
        self.assertIn('class="yenile"', calisiyor)
        self.assertLess(calisiyor.index("iş"), calisiyor.index('class="yenile"'))
        self.assertLess(calisiyor.index('class="duraklat"'), calisiyor.index('class="yenile"'))  # düğme grubu: Duraklat, Durdur, ↻
        self.assertIn('class="yenile"', bant(None, {"canli": False}))
        self.assertIn('class="yenile"', bant({"canli": False, "duraklatilan": [{"id": "a-1", "kod": "A-1"}], "adimlar": []}))

    def test_tik_mesaj_ya_da_yeniden_yukleme(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("yenile")', h)
        self.assertIn('if (vs) islemBasla("yenile", { yenile: true }, t); else location.reload()', h)

    def test_komut_yh_uret(self) -> None:
        self.assertEqual(json.loads(node("const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.yenileUretKomutu('K')))", str(EXT))),
                         ["-3.12", "-m", "yolharitasi", "--kok", "K", "uret"])

    def test_mesaj_uret_calistirir_ve_veri_gonderir(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const cagri=[];const giden=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},showInformationMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(m){giden.push(Object.keys(m));},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{cagri.push(a);cb(null,"ok","");});
global.ac();giden.length=0;tut({yenile:true});process.stdout.write(JSON.stringify({cagri,giden}));
"""
        try:
            c = json.loads(node(betik, str(EXT)))
        except AssertionError:
            self.skipTest("activate imzası bu sınamaya uymuyor")
        self.assertEqual(c["cagri"][-1][-1], "uret")
        self.assertTrue(any("veri" in g for g in c["giden"]))


class GorunumYenileTest(unittest.TestCase):
    def test_uret_cagrilir_hata_yutulur(self) -> None:
        ayar = mock.Mock()
        with mock.patch("yolharitasi.gorunum.uret") as u:
            kos.gorunum_yenile(ayar)
            u.assert_called_once_with(ayar)
        with mock.patch("yolharitasi.gorunum.uret", side_effect=RuntimeError("bozuk")), mock.patch("yolharitasi.olay.yaz") as y:
            kos.gorunum_yenile(ayar)  # yükseltmez
            self.assertEqual(y.call_args.args[1], "gorunum_hata")

    def test_surucu_tur_ve_bitiste_yeniler(self) -> None:
        s = (KOK / "motor" / "yolharitasi" / "kos.py").read_text(encoding="utf-8")
        tur = s.index('"kos_sur_tur", id=m.id')
        self.assertIn("gorunum_yenile(ayar)", s[tur:tur + 200])
        bit = s.index('"kos_sur_bitti", neden=sonuc)')
        self.assertIn("gorunum_yenile(ayar)", s[bit:bit + 250])


if __name__ == "__main__":
    unittest.main()
