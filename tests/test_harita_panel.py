"""VS Code paneli (eklenti/yh-harita) sahte vscode ile node sınaması: MOT-HRT-3a."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")

BETIK = r"""
const path = require("path"), fs = require("fs");
const ext = require(process.argv[2]);
const kok = process.argv[3];
const cmds = {}, izle = [], mesaj = [];
let html = "", olu = false;
const vscode = {
  workspace: {
    workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: (p) => {
      const w = { p, c: [], onDidChange(f) { w.c.push(f); }, onDidCreate() {}, onDidDelete() {}, dispose() {} };
      izle.push(w); return w;
    },
  },
  RelativePattern: function (b, p) { this.pattern = p; },
  ViewColumn: { Beside: 2 },
  window: {
    showWarningMessage() {},
    createWebviewPanel: () => ({
      reveal() {}, onDidDispose() {},
      webview: { set html(v) { html = v; }, postMessage: (m) => mesaj.push(m) },
    }),
  },
  commands: { registerCommand: (ad, f) => { cmds[ad] = f; } },
};
const ctx = { subscriptions: [] };
ext.activate(ctx, vscode);
cmds["yh.haritayiAc"]();
const ilk = mesaj.length;
fs.writeFileSync(path.join(kok, "yol-haritasi", "_durum", "kos_canli.json"),
  JSON.stringify({ madde: { kod: "B-2" }, guncelleme: Date.now() / 1000 }));
izle.filter((w) => !w.p.pattern.endsWith("CANLI.md")).forEach((w) => w.c.forEach((f) => f()));
console.log(JSON.stringify({
  komut: Object.keys(cmds), izleyici: izle.map((w) => w.p.pattern), html: html.length > 500,
  gomulu: html.includes('id="veri"') && html.includes("kokpitHtml"),
  ilk: mesaj[ilk - 1], son: mesaj[mesaj.length - 1], sayi: mesaj.length - ilk,
}));
"""


@unittest.skipUnless(NODE, "node yok")
class PanelTest(unittest.TestCase):
    def test_komut_izleme_vurgu(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "harita.json").write_text(json.dumps({"pano": {"x": 1}}), encoding="utf-8")
            (d / "kos_canli.json").write_text(
                json.dumps({"madde": {"kod": "A-1"}, "guncelleme": 1.0}), encoding="utf-8"
            )
            js = Path(t) / "s.js"
            js.write_text(BETIK, encoding="utf-8")
            p = subprocess.run(
                [NODE, str(js), str(KOK / "eklenti" / "yh-harita" / "extension.js"), t],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(p.stdout)
        self.assertEqual(o["komut"], ["yh.eklentiyiGuncelle", "yh.yenile", "yh.haritayiAc"])
        # + CANLI.md, notlar, .git/logs/HEAD, refs/remotes (push); operasyon: ekip_esler.json, kos_dur_istegi, duraklat/
        self.assertEqual(len(o["izleyici"]), 9)
        self.assertTrue(o["html"] and o["gomulu"])
        self.assertEqual(o["ilk"]["canli"], "")  # bayat kayıt vurgulanmaz
        self.assertEqual(o["ilk"]["veri"]["pano"], {"x": 1})
        self.assertEqual(o["son"]["canli"], "B-2")  # dosya değişince çalışan madde
        self.assertGreaterEqual(o["sayi"], 2)

    def test_paket_komutu(self):
        p = json.loads((KOK / "eklenti" / "yh-harita" / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(p["contributes"]["commands"][0]["command"], "yh.haritayiAc")
        self.assertEqual(p["contributes"]["commands"][0]["title"], "yh: Haritayı aç")

    def test_sayfa_mesaj_dinler(self):
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn('addEventListener("message"', h)
        self.assertIn("calisiyor", h)


if __name__ == "__main__":
    unittest.main()
