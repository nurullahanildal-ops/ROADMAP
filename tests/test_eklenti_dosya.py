# ruff: noqa: E501 (gömülü JS satırları)
"""Dosya Merkezi (EKO-KPT-5a): izinli kökler, traversal reddi, arama / tür / sıralama, TreeView (sahte vscode, node)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

DOSYA = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita" / "src" / "dosya"
NODE = shutil.which("node")

VERI = r"""
const a = require(process.argv[1] + "/agac.js"), k = process.argv[2], dis = process.argv[3];
const t = a.tara(k).dosyalar;
console.log(JSON.stringify({
  red: ["..", "../" + require("path").basename(dis), dis, ".git/config", "a\0", "yok", "bag/gizli.txt"].map((r) => a.coz(k, r)),
  izin: !!a.coz(k, "alt/b.md"),
  kokler: a.kokler([{ ad: "p", kok: k }, { ad: "q", kok: k }, { kok: k + "/yok" }, null]).map((x) => x.ad),
  liste: a.listele(k, "").map((d) => d.ad),
  disListe: a.listele(k, ".."),
  tarama: t.map((d) => d.yol).sort(),
  kesildi: a.tara(k, 1).kesildi,
  ara: a.sec(t, { ara: "ALT/" }).map((d) => d.yol),
  tur: a.sec(t, { tur: ".js" }).map((d) => d.yol),
  buyuk: a.sec(t, { sira: "buyuk" })[0].yol,
  yeni: a.sec(t, { sira: "yeni" })[0].yol,
  turler: a.turler(t),
  kirinti: a.kirinti("p", "alt/b.md"),
}));
"""

GORUNUM = r"""
const d = require(process.argv[1] + "/index.js"), k = process.argv[2];
const komut = {}, cevap = [];
let secim = null;
const view = { message: "", onDidChangeSelection: (f) => { secim = f; } };
let saglayici = null;
const vscode = {
  EventEmitter: class { constructor() { this.event = () => {}; } fire() {} },
  TreeItem: class { constructor(l, c) { this.label = l; this.collapsibleState = c; } },
  TreeItemCollapsibleState: { None: 0, Collapsed: 1 },
  Uri: { file: (y) => y },
  window: { createTreeView: (id, s) => { saglayici = s.treeDataProvider; view.id = id; return view; },
    showQuickPick: async (l) => l.find((x) => x.label === cevap[0]), showInputBox: async () => cevap[0],
    showWarningMessage: async () => { uyari++; } },
  commands: { registerCommand: (ad, f) => { komut[ad] = f; return {}; },
    executeCommand: async (ad, y) => { yapilan.push([ad, y]); } },
  env: { clipboard: { writeText: async (y) => { yapilan.push(["pano", y]); } } },
};
const yapilan = [];
let uyari = 0;
(async () => {
  d.kaydet({ subscriptions: [] }, vscode, async () => [{ ad: "p", kok: k }]);
  const adlar = async (o) => (await saglayici.getChildren(o)).map((x) => x.ad);
  const r = { id: view.id, komutlar: Object.keys(komut).sort() };
  const ust = await saglayici.getChildren();
  r.agac = ust.map((x) => x.ad);
  r.alt = await adlar(ust.find((x) => x.ad === "alt"));
  const oge = saglayici.getTreeItem(ust.find((x) => x.ad === "a.js"));
  r.tamYol = oge.tooltip === oge.resourceUri && require("path").isAbsolute(oge.tooltip);
  secim({ selection: (await saglayici.getChildren(ust.find((x) => x.ad === "alt"))) });
  r.kirinti = view.message.split(" · ")[0];
  cevap[0] = "b.md"; await komut["yh.dosya.ara"](); r.ara = await adlar();
  cevap[0] = ""; await komut["yh.dosya.ara"]();
  cevap[0] = ".js"; await komut["yh.dosya.tur"](); r.tur = await adlar();
  cevap[0] = "Bütün türler"; await komut["yh.dosya.tur"]();
  cevap[0] = "En büyük dosyalar"; await komut["yh.dosya.gorunum"](); r.buyuk = await adlar();
  const a = ust.find((x) => x.ad === "a.js"), alt = ust.find((x) => x.ad === "alt");
  r.tik = [oge.command.command, oge.command.arguments[0] === a, !!saglayici.getTreeItem(alt).command];
  await komut["yh.dosya.ac"](a); await komut["yh.dosya.konum"](alt); await komut["yh.dosya.kopyala"](a);
  await komut["yh.dosya.ac"](alt);
  view.selection = [a]; await komut["yh.dosya.kopyala"]();
  const disari = { ad: "gizli.txt", tam: process.argv[3] + "/gizli.txt", klasor: false };
  for (const ad of ["ac", "konum", "kopyala"]) await komut["yh.dosya." + ad](disari);
  const goreli = (y) => require("path").relative(require("fs").realpathSync.native(k), y);
  r.eylem = yapilan.map(([ne, y]) => [ne, goreli(y)]);
  r.uyari = uyari;
  console.log(JSON.stringify(r));
})();
"""

BAGLAMA = r"""
const e = require(process.argv[1] + "/../../extension.js"), k = process.argv[2];
const komut = [], gorunum = {};
const vscode = {
  EventEmitter: class { constructor() { this.event = () => {}; } fire() {} },
  workspace: { workspaceFolders: [{ uri: { fsPath: k } }] },
  window: { createTreeView: (id, s) => { gorunum[id] = s.treeDataProvider; return { onDidChangeSelection: () => {} }; } },
  commands: { registerCommand: (ad) => { komut.push(ad); return {}; } },
};
(async () => {
  e.activate({ subscriptions: [] }, vscode, (kok, args, bitti) => bitti(new Error("yok"), "", ""));
  const ust = await gorunum["yh.dosyalar"].getChildren();
  console.log(JSON.stringify({ agac: ust.map((x) => x.ad), komutlar: komut.filter((a) => a.startsWith("yh.dosya.")).sort() }));
  process.exit(0);
})();
"""


UZAK = r"""
const d = require(process.argv[1] + "/index.js"), k = process.argv[2], fs = require("fs");
const komut = {}, acilan = [], pano = [], cevap = [];
let saglayici = null, uyari = 0;
const vscode = {
  EventEmitter: class { constructor() { this.event = () => {}; } fire() {} },
  TreeItem: class { constructor(l, c) { this.label = l; this.collapsibleState = c; } },
  TreeItemCollapsibleState: { None: 0, Collapsed: 1 },
  Uri: { file: (y) => y },
  window: { createTreeView: (id, s) => { saglayici = s.treeDataProvider; return { onDidChangeSelection: () => {} }; },
    showInputBox: async () => cevap[0], showWarningMessage: async () => { uyari++; } },
  commands: { registerCommand: (ad, f) => { komut[ad] = f; return {}; }, executeCommand: async (ad, y) => { acilan.push(y); } },
  env: { clipboard: { writeText: async (y) => { pano.push(y); } } },
};
(async () => {
  d.kaydet({ subscriptions: [] }, vscode, async () => [{ ad: "p", kok: k }]);
  const ust = await saglayici.getChildren();
  const grup = ust.filter((x) => x.dosyalar);
  const dosyalar = await saglayici.getChildren(grup[0]);
  const oge = saglayici.getTreeItem(dosyalar[0]);
  await komut["yh.dosya.ac"](dosyalar[0]); await komut["yh.dosya.kopyala"](dosyalar[0]); await komut["yh.dosya.konum"](dosyalar[0]);
  const icerik = fs.readFileSync(acilan[0], "utf8");
  cevap[0] = "yeni"; await komut["yh.dosya.ara"]();
  const arama = (await saglayici.getChildren()).map((x) => [x.makine, x.yol]);
  fs.chmodSync(acilan[0], 0o666); fs.unlinkSync(acilan[0]);
  console.log(JSON.stringify({ grup: grup.map((x) => x.ad), dosyalar: dosyalar.map((x) => x.yol), etiket: oge.description,
    tik: oge.command.command, icerik, pano, uyari, arama }));
})();
"""


@unittest.skipUnless(NODE and shutil.which("git"), "node ya da git kurulu değil")
class UzakDosyaTest(unittest.TestCase):
    def test_oteki_makinenin_dosyasi_etiketli_ve_acilir(self) -> None:
        assert NODE is not None
        with tempfile.TemporaryDirectory() as gecici:
            kok = Path(gecici)

            def git(*a: str) -> None:
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                               cwd=kok, check=True, capture_output=True)

            git("init", "-q", "-b", "main")
            git("config", "yh.makine", "ana")
            git("commit", "-q", "--allow-empty", "-m", "ilk")
            # öteki makine, kendi dalımız ve uzaktan koşu sonucu: yalnız ilki listeye girer
            for ref, ad in (("laptop/mot-1", "yeni ışık.md"), ("ana/mot-2", "bizim.md"), ("uzak/is-3", "sonuc.md")):
                git("checkout", "-q", "-b", "gecici", "main")
                (kok / ad).write_text("uzak içerik", encoding="utf-8")
                git("add", "-A")
                git("commit", "-q", "-m", ad)
                git("update-ref", "refs/remotes/origin/yh/" + ref, "HEAD")
                git("checkout", "-q", "main")
                git("branch", "-q", "-D", "gecici")
            # uzak kopya os.tmpdir()/yh-uzak altına yazılır: node'a ayrı TEMP verilir, gerçek TEMP'te artık kalmaz
            with tempfile.TemporaryDirectory() as temp:
                r = subprocess.run([NODE, "-e", UZAK, DOSYA.as_posix(), str(kok)], capture_output=True, encoding="utf-8",
                                   env={**os.environ, "TEMP": temp, "TMP": temp, "TMPDIR": temp})
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue(Path(temp, "yh-uzak", "laptop").is_dir())
            v = json.loads(r.stdout)
        self.assertEqual(v["grup"], ["Öteki makine: laptop"])
        self.assertEqual(v["dosyalar"], ["yeni ışık.md"])
        self.assertEqual((v["etiket"], v["tik"]), ("laptop · yeni ışık.md", "yh.dosya.ac"))
        self.assertEqual(v["icerik"], "uzak içerik")
        self.assertEqual(v["pano"], ["refs/remotes/origin/yh/laptop/mot-1:yeni ışık.md"])
        self.assertEqual(v["uyari"], 1)
        self.assertEqual(v["arama"], [["laptop", "yeni ışık.md"]])


@unittest.skipUnless(NODE, "node kurulu değil")
class DosyaMerkeziTest(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok, self.dis = Path(gecici.name) / "kok", Path(gecici.name) / "dis"
        self.kok = kok
        for d in (kok / "alt", kok / ".git", kok / "node_modules", self.dis):
            d.mkdir(parents=True)
        for yol, boy, zaman in ((kok / "a.js", 10, 3000), (kok / "alt" / "b.md", 500, 1000), (kok / ".git" / "config", 1, 1),
                                (kok / "node_modules" / "n.js", 1, 1), (self.dis / "gizli.txt", 1, 1)):
            yol.write_text("x" * boy, encoding="utf-8")
            os.utime(yol, (zaman, zaman))
        if os.name == "nt":  # junction: yönetici izni istemez
            subprocess.run(["cmd", "/c", "mklink", "/J", str(kok / "bag"), str(self.dis)], check=True, capture_output=True)
            self.addCleanup(os.rmdir, kok / "bag")
        else:
            os.symlink(self.dis, kok / "bag")

    def kos(self, betik: str) -> dict:
        assert NODE is not None
        r = subprocess.run([NODE, "-e", betik, DOSYA.as_posix(), str(self.kok), str(self.dis)], capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_veri(self) -> None:
        r = self.kos(VERI)
        self.assertEqual(r["red"], [None] * 7)
        self.assertTrue(r["izin"])
        self.assertEqual(r["kokler"], ["p"])
        self.assertEqual(r["liste"], ["alt", "a.js"])
        self.assertEqual(r["disListe"], [])
        self.assertEqual(r["tarama"], ["a.js", "alt/b.md"])
        self.assertTrue(r["kesildi"])
        self.assertEqual((r["ara"], r["tur"], r["buyuk"], r["yeni"]), (["alt/b.md"], ["a.js"], "alt/b.md", "a.js"))
        self.assertEqual(r["turler"], [{"tur": ".js", "adet": 1}, {"tur": ".md", "adet": 1}])
        self.assertEqual(r["kirinti"], "p › alt › b.md")

    def test_gorunum(self) -> None:
        r = self.kos(GORUNUM)
        self.assertEqual(r["id"], "yh.dosyalar")
        self.assertEqual(r["komutlar"], [f"yh.dosya.{a}" for a in ("ac", "ara", "gorunum", "konum", "kopyala", "proje", "tur", "yenile")])
        self.assertEqual(r["tik"], ["yh.dosya.ac", True, False])
        self.assertEqual(r["eylem"], [["vscode.open", "a.js"], ["revealFileInOS", "alt"], ["pano", "a.js"], ["pano", "a.js"]])
        self.assertEqual(r["uyari"], 3)
        self.assertEqual((r["agac"], r["alt"]), (["alt", "a.js"], ["b.md"]))
        self.assertTrue(r["tamYol"])
        self.assertEqual(r["kirinti"], "p › alt › b.md")
        self.assertEqual((r["ara"], r["tur"], r["buyuk"]), (["b.md"], ["a.js"], ["b.md", "a.js"]))

    def test_baglama(self) -> None:
        r = self.kos(BAGLAMA)
        self.assertEqual(r["agac"], ["alt", "a.js"])
        bildirim = json.loads((DOSYA.parent.parent / "package.json").read_text(encoding="utf-8"))["contributes"]
        self.assertIn("yh.dosyalar", [g["id"] for g in bildirim["views"]["yh"]])
        menu = bildirim["menus"]
        for liste in (bildirim["commands"], menu["view/title"] + menu["view/item/context"]):
            self.assertEqual(sorted(c["command"] for c in liste if c["command"].startswith("yh.dosya.")), r["komutlar"])


if __name__ == "__main__":
    unittest.main()
