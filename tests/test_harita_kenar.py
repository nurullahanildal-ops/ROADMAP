"""Etkinlik çubuğu kenar görünümü (MOT-HRT-9): package.json katkıları + sahte vscode ile node sınaması."""
# ruff: noqa: E501
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EKL = KOK / "eklenti" / "yh-harita"
NODE = shutil.which("node")

BETIK = r"""
const ext = require(process.argv[2]);
const kok = process.argv[3];
const cmds = {}, sag = {}, yurutulen = [];
let html = "", mesaj = null;
const vscode = {
  workspace: { workspaceFolders: [{ uri: { fsPath: kok } }], createFileSystemWatcher: () => ({ onDidChange() {}, onDidCreate() {}, onDidDelete() {}, dispose() {} }) },
  RelativePattern: function () {},
  window: { registerWebviewViewProvider: (id, p) => { sag[id] = p; return { dispose() {} }; } },
  commands: { registerCommand: (ad, f) => { cmds[ad] = f; return { dispose() {} }; }, executeCommand: (ad) => yurutulen.push(ad) },
};
ext.activate({ subscriptions: [] }, vscode);
const g = { webview: { cspSource: "csp:", set html(v) { html = v; }, get html() { return html; }, onDidReceiveMessage: (f) => { mesaj = f; } }, onDidDispose() {} };
sag["yh.kenar"].resolveWebviewView(g);
mesaj({ komut: "ac" });
console.log(JSON.stringify({ kayitli: Object.keys(sag), html, yurutulen }));
"""

VERI = {"pano": {"bitis": {"yuzde": 42}, "simdi": {"kod": "X-1", "sade": "Düz cümle <b>"},
                 "kisiden": {"sayi": 3}, "siradaki": [{"kod": f"S-{i}", "sade": f"iş {i}"} for i in range(5)]}}


class Kenar(unittest.TestCase):
    def test_package_katkilari(self):
        d = json.loads((EKL / "package.json").read_text(encoding="utf-8"))
        c = d["contributes"]
        kap = c["viewsContainers"]["activitybar"][0]
        self.assertEqual(kap["icon"], "yh.svg")
        self.assertTrue((EKL / "yh.svg").is_file())
        gor = c["views"][kap["id"]][0]
        self.assertEqual((gor["type"], gor["id"]), ("webview", "yh.kenar"))
        self.assertIn("onView:yh.kenar", d["activationEvents"])

    @unittest.skipUnless(NODE, "node yok")
    def test_kenar_gorunumu(self):
        with tempfile.TemporaryDirectory() as t:
            dur = Path(t) / "yol-haritasi" / "_durum"
            dur.mkdir(parents=True)
            (dur / "harita.json").write_text(json.dumps(VERI), encoding="utf-8")
            js = Path(t) / "k.js"
            js.write_text(BETIK, encoding="utf-8")
            r = subprocess.run([NODE, str(js), str(EKL / "extension.js"), t], capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            o = json.loads(r.stdout)
        h = o["html"]
        self.assertIn("yh.kenar", o["kayitli"])
        self.assertIn("%42", h)
        self.assertIn("Düz cümle &lt;b&gt;", h)
        self.assertIn("3 iş seni bekliyor", h)
        for i in range(3):
            self.assertIn(f"S-{i}", h)
        self.assertNotIn("S-3", h)
        self.assertIn("Haritayı aç", h)
        self.assertIn("var(--vscode-foreground)", h)
        self.assertIn("Content-Security-Policy", h)
        self.assertEqual(o["yurutulen"], ["yh.haritayiAc"])


if __name__ == "__main__":
    unittest.main()
