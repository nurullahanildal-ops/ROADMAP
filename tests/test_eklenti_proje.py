# ruff: noqa: E501
"""Eklenti çok proje (MOT-PRJ-4a): kenar panelde bağlı projeler listesi. Ayarda [[motor]] yoksa komut çalışmaz,
liste görünmez; varsa `yh proje liste --json` sonucu yüzde, sıradaki iş, yarım ve soru sayısıyla gösterilir."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import harita_sayfa
from yolharitasi.dosya import gecici_sil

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

# Sahte VS Code (tık): liste geldikten sonra kenar görünümden ileti yollanır; onay penceresine `secim` döner.
TIK = r"""
const ext=require(process.argv[1]);const kok=process.argv[2];const liste=process.argv[3];
const ileti=JSON.parse(process.argv[4]);const secim=process.argv[5]||undefined;
const komutlar=[],kosu=[],soru=[];let al=null;
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:kok}}],getConfiguration:()=>({get:()=>undefined})},
RelativePattern:function(b,d){this.desen=d;},Uri:{file:(x)=>x},
window:{showWarningMessage(m,o){if(o&&o.modal){soru.push(m);return Promise.resolve(secim);}},showInformationMessage(){},
  registerWebviewViewProvider:(id,p)=>{p.resolveWebviewView({webview:{set html(v){},options:{},onDidReceiveMessage(f){al=f;}}});return{dispose(){}};}},
commands:{registerCommand:()=>({dispose(){}}),executeCommand:(...a)=>{komutlar.push(a);}}};
const calistir=(k,a,cb)=>{if(a.includes("devret"))kosu.push([k,a]);setTimeout(()=>cb(null,a.includes("proje")?liste:"tamam",""),5);};
ext.activate({subscriptions:[]},vscode,calistir);
setTimeout(()=>al(ileti),30);
setTimeout(()=>{console.log(JSON.stringify({komutlar,kosu,soru}));},80);
"""


class HaritaSayfasiMotorlar(unittest.TestCase):
    """Harita.html yedeğinde salt okunur Motorlar bölümü (MOT-PRJ-8)."""

    def test_bolum_cizilir(self) -> None:
        yol = str(Path(tempfile.gettempdir()) / "m" / "Roadmap.md")
        s = harita_sayfa.html({"motorlar": [{**LISTE[0], "harita": yol}, LISTE[1]]})
        b = s[s.index('<div id="motorlar">') : s.index('<div id="cekmece">')]
        for parca in ("<h3>Motorlar</h3>", "<b>Modelleyici</b> %42", 'value="42"', "sıradaki MOD-A-1 Göz &lt;kenarı&gt;",
                      "1 yarım", "2 soru", "yh kurulu değil (/yh-kur)", f'href="{Path(yol).as_uri()}"'):
            self.assertIn(parca, b)
        self.assertNotIn("<kenarı>", b)
        self.assertNotIn("<button", b, "salt okunur")

    def test_motor_yoksa_iz_yok(self) -> None:
        for veri in ({}, {"motorlar": []}):
            self.assertNotIn('<div id="motorlar">', harita_sayfa.html(veri))


@unittest.skipUnless(NODE, "node yok")
class EklentiProje(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.d)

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

    def test_panel_motorlar_bolumu(self) -> None:
        kod = ("const e=require(process.argv[1]);const l=JSON.parse(process.argv[2]);"
               "console.log(JSON.stringify([e.motorBolumu(l),e.sayfa({motorlar:l},{nonce:'N'}),e.sayfa({motorlar:[]}),e.motorBolumu(null)]))")
        bolum, dolu, bos, yok = json.loads(node(kod, str(EXT), json.dumps(LISTE, ensure_ascii=False)))
        self.assertEqual(bolum, harita_sayfa.motorlar_html(LISTE), "panel ile Harita.html aynı bölümü çizer")
        self.assertIn('<div id="motorlar">' + bolum + "</div>", dolu)
        self.assertIn('<script nonce="N">window.addEventListener', dolu)
        self.assertNotIn('<div id="motorlar">', bos)
        self.assertEqual(yok, "")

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

    def test_dugmeler(self) -> None:
        out = node("const e=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(process.argv[2]).map((d)=>e.kenarProjeler([d]))))",
                   str(EXT), json.dumps([LISTE[0], LISTE[1], {**LISTE[1], "hata": "klasör yok"}, {**LISTE[0], "ad": 'a"<b'}]))
        kurulu, kurulmamis, yok, kacisli = json.loads(out)
        self.assertIn('data-komut="projeac"', kurulu)
        self.assertIn('data-komut="projekos"', kurulu)
        self.assertIn('data-komut="projeac"', kurulmamis)
        self.assertNotIn("projekos", kurulmamis)
        self.assertNotIn("<button", yok)
        self.assertIn('data-ad="a&quot;&lt;b"', kacisli)

    def tikla(self, ileti: dict, secim: str = "Koş", kurulu: bool = True) -> dict:
        """Sürücü + motor kurulur, kenardan `ileti` yollanır; motor dosyaları önce = sonra olmalı."""
        (self.d / ".yolharitasi.toml").write_text('[[motor]]\nad = "M"\nkok = "m"\n', encoding="utf-8")
        m = self.d / "m"
        m.mkdir()
        if kurulu:
            (m / ".yolharitasi.toml").write_text("", encoding="utf-8")
        liste = [{"ad": "M", "kok": m.as_posix(), "kurulu": kurulu, "yuzde": 1}]
        r = json.loads(node(TIK, str(EXT), str(self.d), json.dumps(liste), json.dumps(ileti), secim))
        self.assertEqual([x.name for x in m.iterdir()], [".yolharitasi.toml"] if kurulu else [])
        r["m"] = m.as_posix()
        return r

    def test_projede_ac(self) -> None:
        r = self.tikla({"komut": "projeac", "ad": "M", "kok": "C:/baska"})
        self.assertEqual(r["komutlar"], [["vscode.openFolder", r["m"], {"forceNewWindow": True}]], "kök iletiden değil listeden")
        self.assertEqual(r["kosu"], [])

    def test_kos_onayli(self) -> None:
        r = self.tikla({"komut": "projekos", "ad": "M"})
        self.assertEqual(r["kosu"], [[r["m"], ["-3.12", "-m", "yolharitasi", "--kok", r["m"], "kos", "devret", "--kip", "gece"]]])
        self.assertEqual(len(r["soru"]), 1)

    def test_kos_onaysiz_baslamaz(self) -> None:
        r = self.tikla({"komut": "projekos", "ad": "M"}, secim="")
        self.assertEqual(r["kosu"], [])

    def test_kos_kurulu_degil_ve_bilinmeyen_ad(self) -> None:
        r = self.tikla({"komut": "projekos", "ad": "M"}, kurulu=False)
        self.assertEqual((r["kosu"], r["soru"]), ([], []))
        shutil.rmtree(r["m"])
        r = self.tikla({"komut": "projekos", "ad": "Yok"})
        self.assertEqual((r["kosu"], r["soru"], r["komutlar"]), ([], [], []))


if __name__ == "__main__":
    unittest.main()
