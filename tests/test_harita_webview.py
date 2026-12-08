"""Webview eklenti kuralları: CSP + nonce, tema değişkenleri, durum saklama, dar panel (MOT-HRT-11). Sahte vscode ile node sınaması."""
# ruff: noqa: E501  (gömülü JS satırları uzun)
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
HTML = KOK / "harita" / "harita.html"

PANEL = r"""
const path = require("path");
const ext = require(process.argv[2]);
const kok = process.argv[3];
const cmds = {};
let html = "", secenek = null;
const vscode = {
  workspace: {
    workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: () => ({ onDidChange() {}, onDidCreate() {}, onDidDelete() {}, dispose() {} }),
  },
  RelativePattern: function () {},
  Uri: { file: (p) => ({ yol: p, toString: () => "vscode-webview://x/" + path.basename(p) }) },
  ViewColumn: { Beside: 2 },
  window: {
    showWarningMessage() {},
    createWebviewPanel: (a, b, c, o) => { secenek = o; return {
      reveal() {}, onDidDispose() {},
      webview: { cspSource: "https://x.vscode-cdn.net", asWebviewUri: (u) => u, set html(v) { html = v; }, postMessage() {} },
    }; },
  },
  commands: { registerCommand: (ad, f) => { cmds[ad] = f; } },
};
ext.activate({ subscriptions: [] }, vscode);
cmds["yh.haritayiAc"]();
console.log(JSON.stringify({ html, kokler: (secenek.localResourceRoots || []).map((u) => u.yol) }));
"""

# harita.html'in sayfa betiği sahte belge + sahte acquireVsCodeApi ile çalıştırılır (kokpit işlevleri sahte: onlar ayrı sınanır).
DURUM = r"""
const fs = require("fs"), vm = require("vm");
const src = fs.readFileSync(process.argv[2], "utf8");
const betikler = [...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
const sayfaBetigi = betikler[betikler.length - 1];
const baslangic = JSON.parse(process.argv[3]);
function sinif() {
  const k = new Set();
  return { add: (a) => k.add(a), remove: (a) => k.delete(a), contains: (a) => k.has(a),
    toggle: (a, f) => { const ac = f === undefined ? !k.has(a) : !!f; ac ? k.add(a) : k.delete(a); return ac; }, _k: k };
}
function oge(o) {
  const e = Object.assign({ innerHTML: "", textContent: "", classList: sinif(), value: "", checked: false, open: true,
    getAttribute(a) { return (this.attr || {})[a] || null; }, closest: () => null, querySelector: () => null }, o);
  return e;
}
const hatlar = [oge({ attr: { "data-hat": "A" }, open: true }), oge({ attr: { "data-hat": "B" }, open: false })];
const kutu = oge({}), kodKutusu = oge({});
const ogeler = { veri: oge({ textContent: "{}" }), sonbak: oge({}), suzgec: oge({}), kok: oge({}), yol: oge({}), cekmece: oge({}) };
const dinleyici = { doc: {}, win: {} };
const doc = {
  body: oge({}),
  getElementById: (i) => ogeler[i] || null,
  querySelectorAll: (s) => (s === "details.hat" ? hatlar : []),
  querySelector: (s) => (s === "input.kodsec" ? kodKutusu : null),
  addEventListener: (t, f, c) => { (dinleyici.doc[t] = dinleyici.doc[t] || []).push(f); },
};
const kayit = { setState: [], kaydir: [], post: [] };
let durum = baslangic;
const ctx = {
  document: doc, setTimeout: (f) => { f(); return 1; }, clearTimeout() {}, console,
  acquireVsCodeApi: () => ({ getState: () => durum, setState: (s) => { durum = JSON.parse(JSON.stringify(s)); kayit.setState.push(durum); },
    postMessage: (m) => kayit.post.push(m) }),
  matchMedia: () => ({ matches: false }), fetch: () => new Promise(() => {}),
  suzgecHtml: () => "", kokpitHtml: () => "", yerlesimHtml: () => "", metroHtml: () => "", sonBakisHtml: () => "", cekmeceHtml: () => "", metroCekmeceHtml: () => "",
  gezintiYeni: () => ({ yigin: [], i: -1 }), gezintiBagla: (g) => g, gezintiGeri: (g) => g, gezintiIleri: (g) => g, gezintiSonuc: () => null,
};
ctx.window = Object.assign(ctx, { scrollY: 0, scrollTo: (x, y) => kayit.kaydir.push(y),
  addEventListener: (t, f) => { (dinleyici.win[t] = dinleyici.win[t] || []).push(f); } });
vm.createContext(ctx);
vm.runInContext(sayfaBetigi, ctx);
const yan = { acik: hatlar.map((h) => h.open), kodlu: doc.body.classList.contains("kodlu"), kutuIsaretli: kodKutusu.checked, kaydir: kayit.kaydir.slice() };
// hat A kapatılır: toggle olayı (yakalama) -> setState
hatlar[0].open = false;
hatlar[0].classList.add("hat");
dinleyici.doc.toggle.forEach((f) => f({ target: hatlar[0] }));
const sonra1 = JSON.parse(JSON.stringify(durum));
// Kodları göster işaretlenir
const kod = oge({ tagName: "INPUT", checked: false }); kod.classList.add("kodsec"); kod.checked = true;
dinleyici.doc.click.forEach((f) => f({ target: kod, preventDefault() {} }));
// kaydırma
ctx.scrollY = 321; dinleyici.win.scroll.forEach((f) => f());
console.log(JSON.stringify({ yan, sonra1, son: durum }));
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
class WebviewKurallari(unittest.TestCase):
    def test_csp_nonce_ve_yerel_dosyalar(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "yol-haritasi" / "_durum").mkdir(parents=True)
            o = calistir(PANEL, str(KOK / "eklenti" / "yh-harita" / "extension.js"), t)
        h = o["html"]
        csp = re.search(r'Content-Security-Policy" content="([^"]+)"', h)
        self.assertIsNotNone(csp)
        c = csp.group(1)
        self.assertIn("default-src 'none'", c)
        nonce = re.search(r"script-src 'nonce-([^']+)'", c).group(1)
        self.assertNotIn("unsafe-inline", c.split("style-src-attr")[0])
        self.assertIn("style-src https://x.vscode-cdn.net 'nonce-" + nonce + "'", c)
        # her çalışan betik ve <style> aynı nonce'u taşır; hiçbiri çıplak değil
        self.assertNotIn("<script>", h)
        self.assertNotIn("<style>", h)
        for e in re.findall(r"<(?:script|style)\b[^>]*>", h):
            if 'type="application/json"' in e:
                continue
            self.assertIn('nonce="' + nonce + '"', e, e)
        # yerel dosya asWebviewUri ile; MOT-HRT-55: dosya damgası önbelleği deler (güncellemede eski betik gelmez)
        self.assertRegex(h, r'src="vscode-webview://x/kokpit\.js\?v=\d+"')
        self.assertEqual([Path(k).name for k in o["kokler"]], ["harita", "media", "src"])

    def test_nonce_her_acilista_yeni(self):
        e = KOK / "eklenti" / "yh-harita" / "extension.js"
        o = calistir("const e=require(process.argv[2]);console.log(JSON.stringify([e.nonceUret(),e.nonceUret()]))", str(e))
        self.assertNotEqual(o[0], o[1])
        self.assertGreaterEqual(len(o[0]), 16)

    def test_tema_degiskenleri_ve_yedek(self):
        h = HTML.read_text(encoding="utf-8")
        for v in ("--vscode-foreground", "--vscode-editor-background", "--vscode-font-family", "--vscode-textLink-foreground"):
            self.assertRegex(h, r"var\(" + re.escape(v) + r",\s*[^)]+\)", v)  # geri dönüş değeri var
        for sinif in ("vscode-light", "vscode-dark", "vscode-high-contrast"):
            self.assertIn("body." + sinif, h)
        self.assertNotIn("Canvas", h)  # sabit sistem rengi yok
        # sabit açık/koyu gövde rengi yalnız yedek olarak var(...) içinde
        govde = re.search(r"body\{[^}]*\}", h).group(0)
        self.assertNotRegex(govde, r"[^,]\bcolor:#")

    def test_dar_panel_tasma_onlemi(self):
        h = HTML.read_text(encoding="utf-8")
        self.assertIn("overflow-wrap:anywhere", h)
        self.assertIn("minmax(min(280px,100%),1fr)", h)
        self.assertIn("max-width:480px", h)
        self.assertRegex(h, r"details\.hat>summary\{[^}]*flex-wrap:wrap")
        self.assertNotRegex(h, r"min-width:\s*[4-9]\d\dpx")  # 400 px'i aşan sabit alt sınır yok

    def test_durum_geri_yuklenir(self):
        d = {"acik": {"A": False, "B": True}, "kod": True, "kaydir": 120}
        o = calistir(DURUM, str(HTML), json.dumps(d))["yan"]
        self.assertEqual(o["acik"], [False, True])
        self.assertTrue(o["kodlu"] and o["kutuIsaretli"])
        self.assertEqual(o["kaydir"], [120])

    def test_durum_degisince_saklanir(self):
        o = calistir(DURUM, str(HTML), "{}")
        self.assertEqual(o["sonra1"]["acik"], {"A": False})
        self.assertTrue(o["son"]["kod"])
        self.assertEqual(o["son"]["acik"], {"A": False})
        self.assertEqual(o["son"]["kaydir"], 321)


if __name__ == "__main__":
    unittest.main()
