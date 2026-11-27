"""Tıkla aç (MOT-HRT-3b): sahte vscode ile node; madde / sorun / karar / ders notu doğru satırda açılır."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")

BETIK = r"""
const ext = require(process.argv[2]);
const kok = process.argv[3];
let alici = null; const acilan = [], uyari = [];
const vscode = {
  workspace: {
    workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: () => ({ onDidChange() {}, onDidCreate() {}, onDidDelete() {}, dispose() {} }),
    openTextDocument: (u) => Promise.resolve({ yol: u.fsPath }),
  },
  Uri: { file: (p) => ({ fsPath: p }) },
  Range: function (a, b, c, d) { this.satir = a; },
  RelativePattern: function () {},
  ViewColumn: { Beside: 2 },
  window: {
    showWarningMessage: (m) => uyari.push(m),
    showTextDocument: (d, o) => { acilan.push({ yol: d.yol, satir: o.selection.satir }); },
    createWebviewPanel: () => ({
      reveal() {}, onDidDispose() {},
      webview: { set html(v) {}, postMessage() {}, onDidReceiveMessage: (f) => { alici = f; } },
    }),
  },
  commands: { registerCommand: (ad, f) => { if (ad === "yh.haritayiAc") f(); } },
};
ext.activate({ subscriptions: [] }, vscode);
for (const [tur, ref] of [["madde", "A-1"], ["sorun", "S-0001"], ["karar", "K-0002"], ["ders", "Bir ders"], ["madde", "ZZ-9"]])
  alici({ ac: { tur, ref } });
setTimeout(() => console.log(JSON.stringify({ acilan, uyari })), 50);
"""


@unittest.skipUnless(NODE, "node yok")
class AcTest(unittest.TestCase):
    def test_not_satirda_acilir(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t) / "yol-haritasi"
            for d in ("_durum", "alanlar", "sorunlar", "kararlar", "hafiza"):
                (r / d).mkdir(parents=True)
            (r / "_durum" / "harita.json").write_text("{}", encoding="utf-8")
            (r / "alanlar" / "X.md").write_text("# X\n\n- [ ] **1** a [id:: a-1] ^a-1\n", encoding="utf-8")
            (r / "sorunlar" / "S-0001 sorun.md").write_text("s", encoding="utf-8")
            (r / "kararlar" / "K-0002 karar.md").write_text("k", encoding="utf-8")
            (r / "hafiza" / "Bir ders.md").write_text("d", encoding="utf-8")
            js = Path(t) / "s.js"
            js.write_text(BETIK, encoding="utf-8")
            p = subprocess.run(
                [NODE, str(js), str(KOK / "eklenti" / "yh-harita" / "extension.js"), t],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(p.stdout)
        ad = [(Path(a["yol"]).name, a["satir"]) for a in o["acilan"]]
        self.assertEqual(ad, [("X.md", 2), ("S-0001 sorun.md", 0), ("K-0002 karar.md", 0), ("Bir ders.md", 0)])
        self.assertEqual(len(o["uyari"]), 1)

    def test_sayfa_tiklama_baglanti(self):
        k = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn('data-tur="', k)
        self.assertIn("acquireVsCodeApi", h)
        self.assertIn("postMessage", h)


if __name__ == "__main__":
    unittest.main()
