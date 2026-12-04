# ruff: noqa: E501
"""Eklenti çok proje (MOT-PRJ-4a): kenar panelde bağlı projeler listesi. Ayarda [[motor]] yoksa komut çalışmaz,
liste görünmez; varsa `yh proje liste --json` sonucu yüzde, sıradaki iş, yarım ve soru sayısıyla gösterilir."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")

LISTE = [
    {"ad": "Modelleyici", "kok": "C:/x/m", "takma": [], "kurulu": True, "yuzde": 42, "biten": 21, "toplam": 50,
     "imlec": "MOD-A-1", "imlec_baslik": "Göz <kenarı>", "yarim": ["MOD-A-2"], "soru": 2},
    {"ad": "Boş", "kok": "C:/x/b", "takma": [], "kurulu": False, "hata": "yh kurulu değil (/yh-kur)"},
]


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


# Sahte VS Code: yalnız kenar görünüm; calistir çağrıları kaydedilir, `proje` çağrısına LISTE döner.
SAHTE = r"""
const ext=require(process.argv[1]);const kok=process.argv[2];const liste=process.argv[3];
const cagri=[];let html="";
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:kok}}],getConfiguration:()=>({get:()=>undefined})},
RelativePattern:function(b,d){this.desen=d;},Uri:{file:(x)=>x},
window:{showWarningMessage(){},showInformationMessage(){},
  registerWebviewViewProvider:(id,p)=>{p.resolveWebviewView({webview:{set html(v){html=v;},options:{},onDidReceiveMessage(){}}});return{dispose(){}};}},
commands:{registerCommand:()=>({dispose(){}}),executeCommand(){}}};
const calistir=(k,a,cb)=>{cagri.push(a.slice(5));setTimeout(()=>cb(null,a.includes("proje")?liste:"",""),5);};
ext.activate({subscriptions:[]},vscode,calistir);
setTimeout(()=>{console.log(JSON.stringify({cagri,html}));},60);
"""


@unittest.skipUnless(NODE, "node yok")
class EklentiProje(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)

    def kos(self, ayar: str | None) -> dict:
        if ayar is not None:
            (self.d / ".yolharitasi.toml").write_text(ayar, encoding="utf-8")
        return json.loads(node(SAHTE, str(EXT), str(self.d), json.dumps(LISTE, ensure_ascii=False)))

    def test_komut(self) -> None:
        out = node("const e=require(process.argv[1]);console.log(JSON.stringify(e.projeKomutu('K')))", str(EXT))
        self.assertEqual(json.loads(out), ["-3.12", "-m", "yolharitasi", "--kok", "K", "proje", "liste", "--json"])

    def test_ozet_bozuk_null(self) -> None:
        out = node("const e=require(process.argv[1]);console.log(JSON.stringify([e.projeOzet('x'),e.projeOzet('{}'),e.projeOzet('[{\"ad\":\"a\"},1,{}]')]))", str(EXT))
        self.assertEqual(json.loads(out), [None, None, [{"ad": "a"}]])

    def test_bos_liste_bolum_yok(self) -> None:
        out = node("const e=require(process.argv[1]);console.log(JSON.stringify([e.kenarProjeler([]),e.kenarProjeler(null)]))", str(EXT))
        self.assertEqual(json.loads(out), ["", ""])

    def test_motor_yoksa_komut_calismaz(self) -> None:
        for ayar in (None, 'ad = "tek"\n', '# [[motor]] yorum\n'):
            r = self.kos(ayar)
            self.assertNotIn(["proje", "liste", "--json"], r["cagri"])
            self.assertNotIn("Bağlı projeler", r["html"])

    def test_motor_varsa_liste_gorunur(self) -> None:
        r = self.kos('ad = "surucu"\n\n[[motor]]\nad = "Modelleyici"\nkok = "C:/x/m"\n')
        self.assertEqual(r["cagri"].count(["proje", "liste", "--json"]), 1)
        h = r["html"]
        self.assertIn("Bağlı projeler", h)
        self.assertIn("<b>Modelleyici</b> %42", h)
        self.assertIn("sıradaki MOD-A-1 Göz &lt;kenarı&gt;", h, "başlık kaçırılır")
        self.assertIn("1 yarım", h)
        self.assertIn("2 soru", h)
        self.assertIn("<b>Boş</b>", h)
        self.assertIn("yh kurulu değil (/yh-kur)", h)
        self.assertNotIn("<kenarı>", h)


if __name__ == "__main__":
    unittest.main()
