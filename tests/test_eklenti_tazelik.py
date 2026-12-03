# ruff: noqa: E501
"""Eklenti tazeliği ve tıklamalar: her işlemde kendiliğinden yenileme (tek üretim sırası, git izleme, düğme sonrası),
Buradasın / madde tıkı görev tanımını panelde açar, kanıttaki dosya adı editörde açılır, koşu sonu dosya listesi,
kenar kokpit tıkı, uzun komut süre sınırı, eski eklenti uyarısı."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
PAKET = KOK / "eklenti" / "yh-harita" / "package.json"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


# Sahte VS Code: izleyiciler desenleriyle tutulur (tetiklenebilir), panel iletileri ve açılan belgeler kaydedilir.
SAHTE = r"""
const ext=require(process.argv[1]);const kok=process.argv[2];
let tut=null,kenarTut=null;const cagri=[],gelen=[],acilan=[],uyari=[],izle={},secenek=[];
const izleyici=(p)=>{const w={f:[],onDidChange(f){w.f.push(f)},onDidCreate(f){w.f.push(f)},onDidDelete(f){w.f.push(f)},dispose(){}};izle[p]=w;return w;};
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:kok}}],createFileSystemWatcher:(p)=>izleyici(p.desen),
  openTextDocument:(u)=>{acilan.push(u);return Promise.resolve({});},getConfiguration:()=>({get:()=>undefined})},
RelativePattern:function(b,d){this.desen=d;},ViewColumn:{Beside:2},Uri:{file:(x)=>x},
window:{showWarningMessage(m){uyari.push(m);},showInformationMessage(){},showTextDocument(){},
  createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(x){gelen.push(x);},onDidReceiveMessage:(f)=>{tut=f;}}}),
  registerWebviewViewProvider:(id,p)=>{p.resolveWebviewView({webview:{set html(v){},options:{},onDidReceiveMessage:(f)=>{kenarTut=f;}}});return{dispose(){}};}},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}},executeCommand:(a)=>{if(a==="yh.haritayiAc")global.ac();}}};
const calistir=(k,a,cb,p,s)=>{cagri.push(a.slice(5));secenek.push(s||null);setTimeout(()=>cb(null,"tamam",""),5);};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,calistir);
const bitir=(ms)=>setTimeout(()=>process.stdout.write(JSON.stringify({cagri,gelen,acilan,uyari,desen:Object.keys(izle),secenek})),ms||80);
"""


@unittest.skipUnless(NODE, "node yok")
class UretSirasiTest(unittest.TestCase):
    def test_ayni_anda_gelenler_birlesir_son_durum_kacmaz(self) -> None:
        betik = r"""
const e=require(process.argv[1]);let n=0;const bas=[];
const s=e.uretSirasi((cb)=>{n++;setTimeout(cb,20);},1000);
const r=[s.iste(()=>bas.push('a')),s.iste(()=>bas.push('b')),s.iste(()=>bas.push('c')),s.mesgul()];
setTimeout(()=>{r.push(n,bas.join(''),s.mesgul());process.stdout.write(JSON.stringify(r));},120);
"""
        # ilk istek çalışır; üretim sürerken gelen iki istek tek ek üretimde birleşir; hepsinin geri çağrısı döner
        self.assertEqual(json.loads(node(betik, str(EXT))), [True, False, False, True, 2, "abc", True])


@unittest.skipUnless(NODE, "node yok")
class DosyaYoluTest(unittest.TestCase):
    def test_yalniz_depo_icindeki_var_olan_dosya(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            k = Path(t) / "depo"
            (k / "motor").mkdir(parents=True)
            (k / "motor" / "a.py").write_text("x", encoding="utf-8")
            (k / ".git").mkdir()
            (k / ".git" / "config").write_text("x", encoding="utf-8")
            (Path(t) / "dis.txt").write_text("x", encoding="utf-8")
            girdi = ["motor/a.py", "motor\\a.py", "../dis.txt", str(Path(t) / "dis.txt"), ".git/config", "motor", "yok.py", "", "a\u0000b"]
            k_ = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(JSON.parse(process.argv[3]).map(x=>e.dosyaYolu(process.argv[2],x))))"
            c = json.loads(node(k_, str(EXT), str(k), json.dumps(girdi)))
        self.assertTrue(c[0] and c[0].endswith("a.py"))
        if os.name == "nt":
            self.assertTrue(c[1] and c[1].endswith("a.py"))
        self.assertEqual(c[2:], [None] * 7)


@unittest.skipUnless(NODE, "node yok")
class KendiligindenYenileTest(unittest.TestCase):
    def kos(self, ek: str, kur=None) -> dict:
        with tempfile.TemporaryDirectory() as t:
            if kur:
                kur(Path(t))
            return json.loads(node(SAHTE + ek, str(EXT), t))

    def test_git_degisimi_izlenir_ve_haritayi_yeniler(self) -> None:
        r = self.kos("izle['.git/logs/HEAD'].f.forEach(f=>f());izle['.git/logs/HEAD'].f.forEach(f=>f());bitir(1800);")
        self.assertIn(".git/logs/HEAD", r["desen"])
        self.assertEqual(r["cagri"], [["uret"]], "iki commit olayı tek üretimde birleşir")

    def test_panel_dugmesinden_sonra_yenilenir(self) -> None:
        r = self.kos("global.ac();tut({cevap:{tur:'soru',kod:'A-1',yanit:'evet'}});tut({iste:{tur:'sorun',hedef:'S-1'}});bitir(150);")
        self.assertEqual(r["cagri"][0][0], "cevap")
        self.assertIn(["uret"], r["cagri"])
        self.assertTrue(any("veri" in g for g in r["gelen"]))

    def test_uzun_komutlar_on_dakika(self) -> None:
        r = self.kos("global.ac();tut({kosislem:{ad:'depo'}});bitir(100);")
        # depo: onay penceresi sahte değil (showWarningMessage modal undefined döner) -> vazgeçildi, uygula yok
        self.assertNotIn(["depo", "ac"], r["cagri"])
        k = "const e=require(process.argv[1]);process.stdout.write(String(e.UZUN_SURE))"
        self.assertEqual(node(k, str(EXT)), "600000")
        self.assertIn("{ sure: UZUN_SURE }", EXT.read_text(encoding="utf-8"))

    def test_dosya_iletisi_editorde_acar(self) -> None:
        def kur(t: Path) -> None:
            (t / "motor").mkdir()
            (t / "motor" / "a.py").write_text("x", encoding="utf-8")
        r = self.kos("global.ac();tut({dosya:{yol:'motor/a.py'}});tut({dosya:{yol:'../x.py'}});bitir();", kur)
        self.assertEqual(len(r["acilan"]), 1)
        self.assertTrue(r["acilan"][0].endswith("a.py"))
        self.assertTrue(any("depo dışında" in u for u in r["uyari"]))

    def test_kenar_tiki_hazir_olunca_gosterir(self) -> None:
        r = self.kos("kenarTut({komut:'goster',kod:'A-1'});kenarTut({komut:'goster',kod:'a;b'});tut({hazir:true});bitir();")
        gos = [g["goster"] for g in r["gelen"] if "goster" in g]
        self.assertEqual(gos, ["A-1"], "geçersiz kod gitmez; bekleyen istek sayfa hazır olunca bir kez gider")

    def test_bayat_harita_panel_acilinca_yenilenir(self) -> None:
        def kur(t: Path) -> None:
            d = t / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "harita.json").write_text("{}", encoding="utf-8")
            os.utime(d / "harita.json", (1, 1))
        self.assertEqual(self.kos("global.ac();bitir();", kur)["cagri"], [["uret"]])
        self.assertEqual(self.kos("global.ac();bitir();")["cagri"], [], "harita.json yoksa üretmez")


@unittest.skipUnless(NODE, "node yok")
class PanelTikTest(unittest.TestCase):
    def test_kanittaki_dosya_adi_baglanti_olur(self) -> None:
        k = "const k=require(process.argv[1]);process.stdout.write(k.dosyaBagla(k.esc(process.argv[2])))"
        h = node(k, str(JS), "test 3/3; dosya: eklenti/yh-harita/extension.js, tests/test_a.py ve README.md. sürüm 1.2")
        self.assertIn('data-yol="eklenti/yh-harita/extension.js"', h)
        self.assertIn('data-yol="tests/test_a.py"', h)
        self.assertIn('data-yol="README.md"', h)
        self.assertNotIn('data-yol="1.2"', h)
        self.assertNotIn("<script", node(k, str(JS), "<script>x.js</script>"))

    def test_kosu_sonu_dosyalari_ve_is_tanimi(self) -> None:
        p = {"kosu_sonu": {"satirlar": [{"tur": "commit", "metin": "X: 2 dosya", "ne_yapmali": "Bak", "kod": "A-1", "dosyalar": ["a.py", "b/c.md"]},
                                        {"tur": "sorun", "metin": "S", "ne_yapmali": "Çöz", "kod": None}]}}
        h = node("const k=require(process.argv[1]);process.stdout.write(k.kosuSonu(JSON.parse(process.argv[2])))", str(JS), json.dumps(p))
        self.assertIn('<details class="kdosya">', h)
        self.assertIn('class="dosyaac" data-yol="b/c.md"', h)
        self.assertIn('data-tur="madde" data-ref="A-1"', h)

    def test_ok_simgesi_editorde_acar_ad_panelde(self) -> None:
        h = node("const k=require(process.argv[1]);process.stdout.write(k.maddeHtml({kod:'A-1',baslik:'b',durum:' '},'',''))", str(JS))
        self.assertIn('class="ac vsac"', h)

    def test_sayfa_tiklari(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        for parca in ('t.closest(".burada, .burada-rozet")', "function maddeGoster", 'a.classList.contains("vsac")',
                      "vs.postMessage({ dosya:", "vs.postMessage({ hazir: true })", "if (d.goster)", "ksonucUygula()"):
            self.assertIn(parca, h)

    def test_kenar_isleri_tiklanir(self) -> None:
        v = {"pano": {"simdi": {"kod": "A-1", "sade": "şimdiki"}, "siradaki": [{"kod": "B-2", "sade": "sonraki"}]}}
        h = node("const e=require(process.argv[1]);process.stdout.write(e.kenarSayfa(JSON.parse(process.argv[2]),{nonce:'N',cspSource:''},null))", str(EXT), json.dumps(v))
        self.assertIn('class="git" data-kod="burada"', h)
        self.assertIn('class="git" data-kod="B-2"', h)
        self.assertIn("komut:'goster'", h)

    def test_eski_eklenti_komutu_pakette(self) -> None:
        p = json.loads(PAKET.read_text(encoding="utf-8"))
        self.assertIn("yh.eklentiyiGuncelle", [c["command"] for c in p["contributes"]["commands"]])
        self.assertIn("⚠ eklenti eski", EXT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
