"""Son bakışından beri şeridi ve sürücü durunca bildirim (MOT-HRT-3f); node ile."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")

VERI = {
    "pano": {"kisiden": {"sayi": 2}, "bitis": {"yuzde": 50}},
    "zaman": [{"gun": "2026-11-27", "biten": [{"kod": "A-1", "baslik": "bir"}, {"kod": "A-2", "baslik": "iki"}]}],
    "sorunlar": {
        "acik": [{"id": "S-1", "baslik": "s"}, {"id": "S-2", "baslik": "y<"}],
        "dersler": [{"ad": "d1", "baslik": "D1"}],
    },
}
ONCEKI = {"zaman": "2026-11-26 10:00", "biten": ["A-1"], "sorun": ["S-1"], "ders": []}

BETIK = r"""
const e = require(process.argv[1]), k = require(process.argv[2]);
const veri = JSON.parse(process.argv[3]), onceki = JSON.parse(process.argv[4]);
const f = e.sonBakisFark(veri, onceki);
console.log(JSON.stringify({ f, ilk: e.sonBakisFark(veri, null), msg: e.bildirimMetni(veri, onceki),
  html: k.sonBakisHtml(f), bos: k.sonBakisHtml(e.sonBakisFark(veri, e.anlik(veri, "z"))) }));
"""

SURUCU = r"""
const path = require("path"), fs = require("fs");
const ext = require(process.argv[1]); const kok = process.argv[2];
const izle = [], bildirim = [];
const vscode = {
  workspace: { workspaceFolders: [{ uri: { fsPath: kok } }],
    createFileSystemWatcher: () => {
      const w = { c: [], onDidChange(f) { w.c.push(f); }, onDidCreate() {}, onDidDelete() {}, dispose() {} };
      izle.push(w); return w;
    } },
  RelativePattern: function () {}, StatusBarAlignment: { Left: 1 },
  window: { createStatusBarItem: () => ({ show() {}, hide() {} }), showInformationMessage: (m) => bildirim.push(m) },
  commands: { registerCommand() {} },
};
const d = path.join(kok, "yol-haritasi", "_durum");
const yaz = (c) => fs.writeFileSync(path.join(d, "kos_canli.json"),
  JSON.stringify({ madde: { kod: "A-3" }, guncelleme: c ? Date.now() / 1000 : 1 }));
yaz(true);
ext.activate({ subscriptions: [] }, vscode);
fs.writeFileSync(path.join(d, "harita.json"), process.argv[3]);
yaz(false);
izle.forEach((w) => w.c.forEach((f) => f()));
console.log(JSON.stringify(bildirim));
"""


@unittest.skipUnless(NODE, "node yok")
class SonBakisTest(unittest.TestCase):
    def test_fark_ve_html(self) -> None:
        r = subprocess.run([NODE or "node", "-e", BETIK, str(EXT), str(JS), json.dumps(VERI), json.dumps(ONCEKI)],
                           capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual([m["kod"] for m in o["f"]["biten"]], ["A-2"])
        self.assertEqual([x["id"] for x in o["f"]["sorun"]], ["S-2"])
        self.assertEqual([x["baslik"] for x in o["f"]["ders"]], ["D1"])
        self.assertIsNone(o["ilk"])
        self.assertEqual(o["msg"], "yh: 1 iş bitti, 2 iş seni bekliyor")
        self.assertIn("A-2", o["html"])
        self.assertIn("yeni sorun", o["html"])
        self.assertEqual(o["bos"], "")

    def test_surucu_durunca_bildirim(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "harita.json").write_text(json.dumps({"pano": {"kisiden": {"sayi": 0}}}), encoding="utf-8")
            r = subprocess.run([NODE or "node", "-e", SURUCU, str(EXT), t, json.dumps(VERI)],
                               capture_output=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), ["yh: 2 iş bitti, 2 iş seni bekliyor"])


if __name__ == "__main__":
    unittest.main()
