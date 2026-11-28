"""Hap tıklayınca CANLI.md son adımlar çekmecesi; dosya izlenir, canlı yenilenir (MOT-HRT-21a)."""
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
let alici = null;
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
      webview: { set html(v) {}, postMessage: (m) => mesaj.push(m), onDidReceiveMessage: (f) => { alici = f; } },
    }),
  },
  commands: { registerCommand: (ad, f) => { cmds[ad] = f; } },
};
ext.activate({ subscriptions: [] }, vscode);
cmds["yh.haritayiAc"]();
const md = path.join(kok, "yol-haritasi", "_durum", "CANLI.md");
const canli = () => mesaj.filter((m) => m.canlimd).map((m) => m.canlimd);
alici({ canlimd: true });
const ilk = canli().slice();
fs.writeFileSync(md, "# Şimdi yürüyen: B-2\n- 10:00:01 **Bash** · ls\n");
izle.filter((w) => w.p.pattern.endsWith("CANLI.md")).forEach((w) => w.c.forEach((f) => f()));
const son = canli().slice(-1)[0];
console.log(JSON.stringify({ ilk, son, sayi: canli().length }));
"""


@unittest.skipUnless(NODE, "node yok")
class CanliMdTest(unittest.TestCase):
    def test_tikla_oku_dosya_degisince_yenile(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "harita.json").write_text(json.dumps({"pano": {}}), encoding="utf-8")
            (d / "CANLI.md").write_text("# Şimdi yürüyen: A-1\n", encoding="utf-8")
            js = Path(t) / "s.js"
            js.write_text(BETIK, encoding="utf-8")
            p = subprocess.run(
                [NODE, str(js), str(KOK / "eklenti" / "yh-harita" / "extension.js"), t],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(p.stdout)
        self.assertTrue(o["ilk"][0]["ok"])
        self.assertIn("A-1", o["ilk"][0]["md"])
        self.assertIn("B-2", o["son"]["md"])  # izleyici tetiklenince yeni içerik
        self.assertEqual(o["sayi"], 2)

    def test_sayfa_hap_ve_cekmece(self):
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        k = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        self.assertIn("canlihap", k)
        self.assertIn("canlimd", h)
        self.assertIn("canliAcik", h)


if __name__ == "__main__":
    unittest.main()
