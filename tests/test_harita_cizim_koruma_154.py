"""Yeniden çizim tık, kaydırma, odak ve Ayrıntı içeriğini kaybettirmez (MOT-BAS-154, derse karşı önlem). Sahte belge ile node sınaması."""
# ruff: noqa: E501  (gömülü JS satırları uzun)
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
HTML = KOK / "harita" / "harita.html"
EKLENTI = KOK / "eklenti" / "yh-harita" / "extension.js"

# Panel sayfası: #kok innerHTML'i her yazıldığında içindeki öğeler yenilenir (kaydırma 0, odak gövdeye düşer, Ayrıntı boş).
PANEL = r"""
const fs = require("fs"), vm = require("vm");
const src = fs.readFileSync(process.argv[2], "utf8");
const betikler = [...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
function sinif(...ilk) {
  const k = new Set(ilk);
  return { add: (a) => k.add(a), remove: (a) => k.delete(a), contains: (a) => k.has(a),
    toggle: (a, f) => { const ac = f === undefined ? !k.has(a) : !!f; ac ? k.add(a) : k.delete(a); return ac; } };
}
function oge(o) {
  return Object.assign({ innerHTML: "", textContent: "", className: "", classList: sinif(), value: "", children: [], scrollTop: 0, scrollLeft: 0,
    getAttribute(a) { return (this.attr || {})[a] || null; }, hasAttribute(a) { return a in (this.attr || {}); },
    closest: () => null, querySelector: () => null }, o);
}
const sayac = { kok: 0, bant: 0 };
const govde = oge({});
const dinleyici = { doc: {}, win: {} };
let ray, kutu, ayrinti;
const doc = { body: govde, activeElement: govde };
function icerikYenile() {
  ray = oge({ className: "mray" });
  kutu = oge({ tagName: "INPUT", classList: Object.assign(sinif("f-q"), { 0: "f-q" }), selectionStart: 0, selectionEnd: 0,
    focus() { doc.activeElement = this; }, setSelectionRange(b, s) { this.selectionStart = b; this.selectionEnd = s; } });
  ayrinti = oge({});
  doc.activeElement = govde;
}
icerikYenile();
let kokHtml = "";
const kok = oge({ contains: (e) => e === kutu });
Object.defineProperty(kok, "innerHTML", { get: () => kokHtml, set(v) { kokHtml = v; sayac.kok++; icerikYenile(); } });
let bantHtml = "";
const bant = oge({ firstElementChild: null });
Object.defineProperty(bant, "innerHTML", { get: () => bantHtml, set(v) { bantHtml = v; sayac.bant++; this.firstElementChild = {}; } });
const sabit = { veri: oge({ textContent: "{}" }), sonbak: oge({}), suzgec: oge({}), yol: oge({}), cekmece: oge({}), kok, canlibant: bant };
Object.assign(doc, {
  getElementById: (i) => (i === "ayrinti" ? ayrinti : sabit[i] || null),
  querySelectorAll: (s) => (s.includes(".mray") ? [ray] : []),
  querySelector: (s) => (s.startsWith("#kok input.f-q") ? kutu : s === '.panel[data-panel="ayrinti"]' ? { hidden: false } : null),
  addEventListener: (t, f) => { (dinleyici.doc[t] = dinleyici.doc[t] || []).push(f); },
});
const post = [];
let bantMetni = "";
const ctx = {
  document: doc, setTimeout: (f) => { f(); return 1; }, clearTimeout() {}, console,
  acquireVsCodeApi: () => ({ getState: () => ({}), setState() {}, postMessage: (m) => post.push(m) }),
  matchMedia: () => ({ matches: false }), fetch: () => new Promise(() => {}),
  suzgecHtml: () => "", kokpitHtml: () => "", yerlesimHtml: () => "<div></div>", metroHtml: () => "", sonBakisHtml: () => "", cekmeceHtml: () => "", metroCekmeceHtml: () => "",
  maddeAciklamaHtml: (v, k) => "tanim " + k, canliBantHtml: () => bantMetni,
  gezintiYeni: () => ({ yigin: [], i: -1 }), gezintiBagla: (g) => g, gezintiGeri: (g) => g, gezintiIleri: (g) => g, gezintiSonuc: () => null,
};
ctx.window = Object.assign(ctx, { scrollY: 0, scrollTo() {}, addEventListener: (t, f) => { (dinleyici.win[t] = dinleyici.win[t] || []).push(f); } });
vm.createContext(ctx);
vm.runInContext(betikler[betikler.length - 1], ctx);
const ileti = (d) => dinleyici.win.message.forEach((f) => f({ data: d }));
const tikla = (t) => dinleyici.doc.click.forEach((f) => f({ target: t, preventDefault() {} }));
const veri = (n) => ({ n, yol: [{ kod: "X-1", alan: "A" }] });
const sonuc = {};

ileti({ veri: veri(1) });
// Ayrıntı açılır; kişi ray'i kaydırır, arama kutusuna yazar
const bag = oge({ classList: sinif("ac"), attr: { "data-tur": "madde", "data-ref": "X-1" } });
bag.closest = (s) => (s === ".ac" || s.startsWith("button, a") ? bag : null);
tikla(bag);
sonuc.ayrintiOnce = ayrinti.innerHTML;
ray.scrollTop = 40; ray.scrollLeft = 70;
kutu.focus(); kutu.setSelectionRange(2, 3);
const eskiRay = ray, eskiKutu = kutu, n0 = sayac.kok;

ileti({ veri: veri(1) });
sonuc.ayniVeriCizim = sayac.kok - n0;
ileti({ veri: veri(2) });
sonuc.yeniVeriCizim = sayac.kok - n0;
sonuc.ogelerYenilendi = ray !== eskiRay && kutu !== eskiKutu;
sonuc.kaydir = [ray.scrollTop, ray.scrollLeft];
sonuc.odak = doc.activeElement === kutu;
sonuc.secim = [kutu.selectionStart, kutu.selectionEnd];
sonuc.ayrintiSonra = ayrinti.innerHTML;

// Canlı bant: aynı HTML (ya da yalnız süre yazısı farkı) yeniden çizilmez
const sureli = (s) => '<b>X-1</b><span class="bsure" data-bas="1">' + s + "</span>";
bantMetni = sureli("1 sn"); ileti({ canlidurum: { n: 1 } });
const b0 = sayac.bant;
bantMetni = sureli("9 sn"); ileti({ canlidurum: { n: 2 } });
sonuc.bantAyni = sayac.bant - b0;
bantMetni = "<b>X-2</b>"; ileti({ canlidurum: { n: 3 } });
sonuc.bantFarkli = sayac.bant - b0;

// Düğmenin içindeki <b>'ye tık düğmeye sayılır
const dugme = oge({ classList: sinif("yenile") });
const ic = oge({ tagName: "B", closest: (s) => (s.startsWith("button, a") ? dugme : null) });
const p0 = post.length;
tikla(ic);
sonuc.icTik = post.slice(p0);
sonuc.dugmeKapandi = !!dugme.disabled;
console.log(JSON.stringify(sonuc));
"""

# Kenar kokpit: sahte vscode ile görünüm çözülür, dosya olayı tetiklenir; sonra sayfanın kendi betiği sahte belgede çalıştırılır.
KENAR = r"""
const vm = require("vm");
const ext = require(process.argv[2]);
const kok = process.argv[3];
let saglayici = null, saglayiciAyar = null, tam = 0, html = "";
const iletiler = [], izleyiciler = [];
const bos = () => ({ dispose() {} });
const vscode = {
  workspace: {
    workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: () => ({ onDidChange(f) { izleyiciler.push(f); }, onDidCreate() {}, onDidDelete() {}, dispose() {} }),
  },
  RelativePattern: function () {},
  Uri: { file: (p) => ({ yol: p }) },
  window: { showWarningMessage() {}, registerWebviewViewProvider: (ad, s, a) => { saglayici = s; saglayiciAyar = a; return bos(); } },
  commands: { registerCommand: bos, executeCommand() {} },
};
ext.activate({ subscriptions: [] }, vscode, () => {});
saglayici.resolveWebviewView({ webview: { cspSource: "x", set html(v) { html = v; tam++; }, get html() { return html; },
  postMessage: (m) => { iletiler.push(m); return true; }, onDidReceiveMessage() {} } });
const ilkTam = tam;
izleyiciler.forEach((f) => f()); izleyiciler.forEach((f) => f());
setTimeout(() => {
  const betik = html.match(/<script[^>]*>([\s\S]*?)<\/script>/)[1];
  let yazim = 0;
  const govde = { set innerHTML(v) { yazim++; } };
  const dugme = { addEventListener() {} };
  const dinleyici = { doc: {}, win: {} }, post = [];
  const ctx = {
    acquireVsCodeApi: () => ({ postMessage: (m) => post.push(m) }),
    document: { getElementById: (i) => (i === "govde" ? govde : dugme), addEventListener: (t, f) => { dinleyici.doc[t] = f; } },
    window: { addEventListener: (t, f) => { dinleyici.win[t] = f; } },
  };
  vm.createContext(ctx);
  vm.runInContext(betik, ctx);
  ["<p>1</p>", "<p>1</p>", "<p>2</p>"].forEach((g) => dinleyici.win.message({ data: { govde: g } }));
  const bag = { getAttribute: () => "X-1" };
  dinleyici.doc.click({ target: { closest: (s) => (s === "a.git" ? bag : null) }, preventDefault() {} });
  console.log(JSON.stringify({ ilkTam, tam, govdeIletisi: iletiler.filter((m) => typeof m.govde === "string").length,
    saklar: !!(saglayiciAyar && saglayiciAyar.webviewOptions.retainContextWhenHidden), yazim, post }));
  process.exit(0);
}, 400);
"""


def calistir(betik: str, *args: str) -> dict:
    with tempfile.TemporaryDirectory() as t:
        js = Path(t) / "s.js"
        js.write_text(betik, encoding="utf-8")
        p = subprocess.run([NODE or "node", str(js), *args], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if p.returncode != 0:
            raise AssertionError(p.stderr)
        return json.loads(p.stdout)


@unittest.skipUnless(NODE, "node yok")
class PanelYenidenCizim(unittest.TestCase):
    o: dict

    @classmethod
    def setUpClass(cls):
        cls.o = calistir(PANEL, str(HTML))

    def test_ayni_veri_yeniden_cizilmez(self):
        self.assertEqual(self.o["ayniVeriCizim"], 0)
        self.assertEqual(self.o["yeniVeriCizim"], 1)
        self.assertTrue(self.o["ogelerYenilendi"])  # sınama gerçekten yeni öğelere bakıyor

    def test_ic_kaydirma_korunur(self):
        self.assertEqual(self.o["kaydir"], [40, 70])

    def test_odak_ve_secim_korunur(self):
        self.assertTrue(self.o["odak"])
        self.assertEqual(self.o["secim"], [2, 3])

    def test_ayrinti_icerigi_kalir(self):
        self.assertEqual(self.o["ayrintiOnce"], "tanim X-1")
        self.assertEqual(self.o["ayrintiSonra"], "tanim X-1")

    def test_canli_bant_ayni_html_cizilmez(self):
        self.assertEqual(self.o["bantAyni"], 0)
        self.assertEqual(self.o["bantFarkli"], 1)

    def test_dugme_icindeki_ogeye_tik(self):
        self.assertEqual(self.o["icTik"], [{"yenile": True}])
        self.assertTrue(self.o["dugmeKapandi"])


@unittest.skipUnless(NODE, "node yok")
class KenarYenidenCizim(unittest.TestCase):
    def test_sayfa_bir_kez_yuklenir_sonrasi_yalniz_govde(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "yol-haritasi" / "_durum").mkdir(parents=True)
            o = calistir(KENAR, str(EKLENTI), t)
        self.assertEqual((o["ilkTam"], o["tam"]), (1, 1))
        self.assertEqual(o["govdeIletisi"], 1)  # art arda dosya olayları tek iletide birleşir
        self.assertTrue(o["saklar"])
        self.assertEqual(o["yazim"], 2)  # aynı gövde ikinci kez yazılmaz
        self.assertEqual(o["post"], [{"komut": "goster", "kod": "X-1"}])


if __name__ == "__main__":
    unittest.main()
