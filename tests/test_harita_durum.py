"""Durum çubuğu (MOT-HRT-3c): yüzde + şu anki madde, tıklayınca harita komutu; sahte vscode ile node."""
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
const izle = [], ogeler = [];
const vscode = {
  workspace: { workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: () => {
      const w = { c: [], onDidChange(f) { w.c.push(f); }, onDidCreate() {}, onDidDelete() {}, dispose() {} };
      izle.push(w); return w;
    } },
  RelativePattern: function (b, p) { this.pattern = p; },
  StatusBarAlignment: { Left: 1 },
  window: { createStatusBarItem: () => {
    const o = { text: "", shown: false, show() { o.shown = true; }, hide() {} };
    ogeler.push(o); return o;
  } },
  commands: { registerCommand() {} },
};
ext.activate({ subscriptions: [] }, vscode);
const ilk = ogeler[0].text;
fs.writeFileSync(path.join(kok, "yol-haritasi", "_durum", "kos_canli.json"),
  JSON.stringify({ madde: { kod: "B-2" }, guncelleme: Date.now() / 1000 }));
izle.forEach((w) => w.c.forEach((f) => f()));
console.log(JSON.stringify({ ilk, son: ogeler[0].text, komut: ogeler[0].command, goster: ogeler[0].shown }));
"""


@unittest.skipUnless(NODE, "node yok")
class DurumCubuguTest(unittest.TestCase):
    def test_metin_ve_komut(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            pano = {"bitis": {"yuzde": 84}, "simdi": {"kod": "A-1"}}
            (d / "harita.json").write_text(json.dumps({"pano": pano}), encoding="utf-8")
            js = Path(t) / "s.js"
            js.write_text(BETIK, encoding="utf-8")
            p = subprocess.run(
                [NODE, str(js), str(KOK / "eklenti" / "yh-harita" / "extension.js"), t],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            o = json.loads(p.stdout)
        self.assertEqual(o["ilk"], "yh · %84 · A-1")
        self.assertEqual(o["son"], "yh · %84 · B-2")  # canlı koşu öne geçer
        self.assertEqual(o["komut"], "yh.haritayiAc")
        self.assertTrue(o["goster"])


if __name__ == "__main__":
    unittest.main()
