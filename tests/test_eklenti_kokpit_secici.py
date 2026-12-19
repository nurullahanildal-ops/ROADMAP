# ruff: noqa: E501
"""Eklenti 2 kademeli Grup→Proje kokpit seçici ve Varez-Merkez çoklu ağı sınamaları (sahte vscode, node)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi.dosya import gecici_sil

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


SAHTE_SECIM = r"""
const ext = require(process.argv[1]);
const ana = process.argv[2];
const p1 = process.argv[3];
const p2 = process.argv[4];
const liste = [
  { ad: "roadmap", kok: p1, grup: "merkez", kurulu: true, yuzde: 90, biten: 9, toplam: 10, imlec: "RM-1", imlec_baslik: "İlk", yarim: [], soru: 1 },
  { ad: "onur", kok: p2, grup: "projeler", kurulu: true, yuzde: 40, biten: 4, toplam: 10, imlec: "ON-1", imlec_baslik: "Renk", yarim: ["ON-1"], soru: 2 },
];
const state = {};
const komutlar = [];
let kenarHtml = "";
let kenarIletiler = [];
let kenarAl = null;
let panelIletiler = [];
let panelObj = null;
let dosyaView = null;
const vscode = {
  EventEmitter: class { constructor() { this.event = () => {}; } fire() {} },
  TreeItem: class { constructor(l, c) { this.label = l; this.collapsibleState = c; } },
  TreeItemCollapsibleState: { None: 0, Collapsed: 1 },
  Uri: { file: (x) => x },
  ViewColumn: { Beside: 2 },
  RelativePattern: function(b, d) { this.desen = d; },
  workspace: {
    workspaceFolders: [{ uri: { fsPath: ana } }],
    getConfiguration: () => ({ get: () => undefined }),
    createFileSystemWatcher: () => ({ onDidChange(){}, onDidCreate(){}, onDidDelete(){}, dispose(){} }),
  },
  window: {
    showWarningMessage(){},
    showInformationMessage(){},
    createTreeView: (id, s) => { dosyaView = { id, p: s.treeDataProvider, message: "" }; return { onDidChangeSelection(){}, set message(v){ dosyaView.message = v; }, get message(){ return dosyaView.message; }, dispose(){} }; },
    registerWebviewViewProvider: (id, p) => {
      const isKenar = id === "yh.kenar";
      p.resolveWebviewView({
        webview: {
          options: {},
          set html(v) { if (isKenar) kenarHtml = v; },
          get html() { return isKenar ? kenarHtml : ""; },
          onDidReceiveMessage(f) { if (isKenar) kenarAl = f; },
          postMessage(m) { if (isKenar) kenarIletiler.push(m); },
        },
      });
      return { dispose(){} };
    },
    createWebviewPanel: (id, title) => {
      panelObj = {
        title,
        reveal(){},
        onDidDispose(){},
        webview: {
          html: "",
          onDidReceiveMessage(){},
          postMessage(m) { panelIletiler.push(m); },
        },
      };
      return panelObj;
    },
  },
  commands: {
    registerCommand: (ad, f) => { komutlar.push([ad, f]); return { dispose(){} }; },
    executeCommand: (...a) => { komutlar.push(["exec", ...a]); },
  },
};
const calistir = (k, a, cb) => setTimeout(() => cb(null, a.includes("proje") ? JSON.stringify(liste) : "", ""), 5);
const ctx = {
  subscriptions: [],
  workspaceState: { get: (k) => state[k], update: (k, v) => { state[k] = v; } },
};
ext.activate(ctx, vscode, calistir);
setTimeout(async () => {
  const acKomut = komutlar.find((x) => x[0] === "yh.haritayiAc")[1];
  acKomut();
  const ilkHtml = kenarHtml;
  const ilkSonGovde = kenarIletiler.length ? kenarIletiler[kenarIletiler.length - 1].govde : ilkHtml;
  // 1) Grup değiştir: merkez -> Varez-Merkez çoklu ağı
  kenarAl({ komut: "grupsec", grup: "merkez" });
  const merkezGovde = kenarIletiler[kenarIletiler.length - 1].govde;
  // 2) Sahte kok gönder: yok sayılmalı, gerçek p2 köküne geçmeli
  kenarAl({ komut: "projesec", ad: "onur", kok: "C:/sahte/kotu" });
  const onurGovde = kenarIletiler[kenarIletiler.length - 1].govde;
  const dosyaCocuk = (await dosyaView.p.getChildren()).map((x) => x.ad);
  const openFolderSayisi = komutlar.filter((x) => x[0] === "exec" && x[1] === "vscode.openFolder").length;
  console.log(JSON.stringify({
    ilkSonGovde,
    merkezGovde,
    onurGovde,
    aktifKok: state["yh.aktifKok"],
    panelTitle: panelObj.title,
    sonPanelVeri: panelIletiler.filter((x) => x && x.veri).pop().veri,
    dosyaCocuk,
    openFolderSayisi,
  }));
}, 80);
"""


@unittest.skipUnless(NODE, "node yok")
class EklentiKokpitSeciciTest(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.d)
        self.ana = self.d / "ana"
        self.p1 = self.d / "p1"
        self.p2 = self.d / "p2"
        for p, ad in ((self.ana, "Ana"), (self.p1, "roadmap"), (self.p2, "onur")):
            (p / "yol-haritasi" / "_durum").mkdir(parents=True)
            (p / ".yolharitasi.toml").write_text(
                f'[proje]\nad = "{ad}"\n' + ('\n[[motor]]\nad = "roadmap"\nkok = "../p1"\ngrup = "merkez"\n' if p == self.ana else ""),
                encoding="utf-8",
            )
            (p / "yol-haritasi" / "_durum" / "harita.json").write_text(
                json.dumps({"pano": {"bitis": {"yuzde": 50 if p == self.ana else 40, "biten": 5, "toplam": 10}, "kisiden": {"sayi": 0}}}),
                encoding="utf-8",
            )
        (self.p2 / "onur_dosya.txt").write_text("merhaba", encoding="utf-8")

    def test_bos_liste_secici_yok(self) -> None:
        out = node("const e=require(process.argv[1]);console.log(JSON.stringify([e.gruplari([]),e.kenarSecici([],{})]))", str(EXT))
        self.assertEqual(json.loads(out), [[], ""])

    def test_yerinde_gecis_ve_merkez_agi(self) -> None:
        r = json.loads(node(SAHTE_SECIM, str(EXT), self.ana.as_posix(), self.p1.as_posix(), self.p2.as_posix()))
        self.assertIn('id="yh-grup"', r["ilkSonGovde"])
        self.assertIn('id="yh-proje"', r["ilkSonGovde"])
        self.assertIn("Varez-Projeler", r["ilkSonGovde"])
        self.assertIn("★ Varez-Merkez Çoklu Ağı", r["merkezGovde"])
        self.assertIn("<b>roadmap</b> %90", r["merkezGovde"])
        self.assertIn("<b>Ana</b> %50", r["merkezGovde"])
        self.assertIn("Aktif: onur", r["onurGovde"])
        self.assertEqual(r["aktifKok"], self.p2.as_posix(), "sahte kok yok sayılır, listedeki p2 kullanılır")
        self.assertEqual(r["panelTitle"], "yh Harita · onur")
        self.assertEqual(r["sonPanelVeri"]["pano"]["bitis"]["yuzde"], 40)
        self.assertIn("onur_dosya.txt", r["dosyaCocuk"])
        self.assertEqual(r["openFolderSayisi"], 0, "yerinde geçiş yeni pencere açmaz")


if __name__ == "__main__":
    unittest.main()
