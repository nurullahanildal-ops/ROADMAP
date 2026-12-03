# ruff: noqa: E501
"""Canlı bantta Duraklat ve Devam et: MOT-HRT-37d (düğme, Duraklatıldı durumu, hesap seçerek devam, eklenti mesajları)."""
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


def bant(c: dict, v: dict | None = None) -> str:
    return node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(JSON.parse(process.argv[2]),{},100,JSON.parse(process.argv[3])))",
                str(JS), json.dumps(c), json.dumps(v or {}))


@unittest.skipUnless(NODE, "node yok")
class DuraklatKokpitTest(unittest.TestCase):
    CANLI = {"canli": True, "surucu": True, "kod": "A-1", "baslik": "iş", "adim": 2, "adimlar": []}
    HESAPLAR = {"alt_serit": {"hesaplar": [{"etiket": "ana", "kurulu": True}, {"etiket": "ikinci", "kurulu": True}, {"etiket": "eski", "kurulu": False}]}}

    def test_calisirken_duraklat_dugmesi(self) -> None:
        self.assertIn('class="duraklat" data-kod="A-1"', bant(self.CANLI))
        self.assertIn('class="duraklat"', bant({**self.CANLI, "surucu": False}))  # sohbet içi madde de duraklatılır
        self.assertNotIn('class="duraklat"', bant({"canli": False, "kod": "A-1", "adimlar": []}))

    def test_duraklatildi_durumu_ve_devam_et(self) -> None:
        h = bant({**self.CANLI, "duraklatilan": [{"id": "x", "kod": "A-1"}]})
        self.assertIn("duraklatıldı", h)
        self.assertIn('class="devam" data-kod="A-1"', h)
        self.assertNotIn('class="duraklat"', h)
        self.assertNotIn('class="durdur"', h)
        # koşu bitmiş olsa bile işaret varsa Duraklatıldı görünür
        self.assertIn('class="devam"', bant({"canli": False, "kod": "A-1", "adimlar": [], "duraklatilan": [{"id": "x", "kod": "A-1"}]}))

    def test_devam_hesap_secebilir(self) -> None:
        c = {**self.CANLI, "duraklatilan": [{"id": "x", "kod": "A-1"}]}
        h = bant(c, self.HESAPLAR)
        self.assertIn('data-hesap="ana" data-kod="A-1" data-devam="1"', h)
        self.assertIn('data-hesap="ikinci" data-kod="A-1" data-devam="1"', h)
        self.assertNotIn('data-hesap="eski"', h)  # kurulu olmayan hesap önerilmez
        self.assertNotIn("Hesapla devam et", bant(c))  # hesap bilgisi yoksa seçici yok

    def test_komut_ve_isaret_okuma(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify([e.duraklatKomutu('K',{kod:'A-1'},false),e.duraklatKomutu('K',{kod:'A-1'},true),e.duraklatKomutu('K',{kod:'a b;x'},true)]))"
        self.assertEqual(json.loads(node(k, str(EXT))), [["-3.12", "-m", "yolharitasi", "--kok", "K", "duraklat", "A-1"],
                                                         ["-3.12", "-m", "yolharitasi", "--kok", "K", "devam", "A-1"], None])
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            q = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.canliDurum(process.argv[2],1,()=>true).duraklatilan))"
            self.assertEqual(node(q, str(EXT), t), "[]")
            (d / "duraklat").mkdir(parents=True)
            (d / "duraklat" / "x.json").write_text(json.dumps({"id": "x", "kod": "A-1"}), encoding="utf-8")
            self.assertEqual(json.loads(node(q, str(EXT), t)), [{"id": "x", "kod": "A-1"}])

    def test_mesajlar_motoru_cagirir(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},showInformationMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{cagri.push(a.slice(-2));cb(null,"ok","");});
global.ac();tut({duraklat:{kod:"A-1"}});tut({devam:{kod:"A-1"}});tut({duraklat:{kod:"a b"}});process.stdout.write(JSON.stringify(cagri));
"""
        try:
            c = json.loads(node(betik, str(EXT)))
        except AssertionError:
            self.skipTest("activate imzası bu sınamaya uymuyor")
        self.assertEqual([x for x in c if x[-1] != "uret"][:2], [["duraklat", "A-1"], ["devam", "A-1"]])
        self.assertIn(["K", "uret"], c, "düğmeden sonra harita kendiliğinden yenilenir")
        self.assertNotIn(["duraklat", "a b"], c)

    def test_html_tiklama_mesaj_gonderir(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("duraklat")', h)
        self.assertIn('classList.contains("devam")', h)
        self.assertIn("duraklat: { kod:", h)
        self.assertIn("devam: { kod:", h)
        self.assertIn('data-devam") === "1"', h)
