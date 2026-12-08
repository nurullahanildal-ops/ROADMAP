# ruff: noqa: E501 (gömülü JS satırları)
"""Çıktı kartı (EKO-KPT-6a): düğmeler, kaçışlama, tık güvenliği, görünüm bağlama (sahte vscode, node)."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

EKLENTI = Path(__file__).resolve().parent.parent / "eklenti" / "yh-harita"
NODE = shutil.which("node")

BETIK = r"""
const kart = require(process.argv[1] + "/src/cikti/kart.js"), c = require(process.argv[1] + "/src/cikti");
const p = require("path"), k = process.argv[2];
const oge = (ad, ek) => Object.assign({ ad, tam: p.join(k, ad), boy: 2048, degisim: "2026-01-02T10:00:00+03:00", var: true, kaynak: "katalog", ajan: "modelleme", proje: "p" }, ek);
const liste = [oge("a.stl"), oge("b.blend"), oge("r.md"), oge("h.html"), oge("kur.exe"), oge("yok.stl", { var: false }),
  oge("<img>.md", { kaynak: "kosu", ajan: "" })];
const veri = { sayi: liste.length, katalog: "okundu", liste };
const yapilan = [], gonderilen = [];
let saglayici = null, alici = null, kimlik = "";
const vscode = {
  Uri: { file: (y) => y },
  window: { registerWebviewViewProvider: (id, s) => { kimlik = id; saglayici = s; return {}; },
    showWarningMessage: async () => { yapilan.push(["uyari"]); } },
  commands: { executeCommand: async (ad, y) => { yapilan.push([ad, p.basename(y)]); } },
  env: { clipboard: { writeText: async (y) => { yapilan.push(["pano", p.basename(y)]); } },
    openExternal: async (y) => { yapilan.push(["dis", p.basename(y)]); } },
};
(async () => {
  c.kaydet({ subscriptions: [] }, vscode, async () => veri);
  const w = { webview: { onDidReceiveMessage: (f) => { alici = f; }, postMessage: async (m) => { gonderilen.push(m.govde); } } };
  saglayici.resolveWebviewView(w);
  await alici({ is: "yenile" });
  const t = (is, ad) => alici({ is, yol: p.join(k, ad) });
  await t("stl", "a.stl"); await t("blender", "b.blend"); await t("rapor", "r.md"); await t("rapor", "h.html");
  await t("konum", "a.stl"); await t("kopyala", "yok.stl");
  const once = yapilan.length;
  await t("rapor", "kur.exe"); await t("stl", "yok.stl"); await t("konum", "disarida.txt"); await t("sil", "a.stl"); await alici(null);
  const reddedilen = yapilan.length - once;
  await t("rapor", "silinen.md"); // listede yok
  require("fs").unlinkSync(p.join(k, "r.md"));
  await t("rapor", "r.md"); // listede var, diskten silinmiş
  const bas = yapilan.length;
  await t("klasor", "a.stl"); await t("ajan", "a.stl"); await t("makine", "a.stl"); await t("komut", "kur.exe");
  await t("klasor", "yok.stl"); await t("komut", "yok.stl"); await t("ajan", "<img>.md"); // düğmesi olmayanlar
  const islem = yapilan.splice(bas);
  console.log(JSON.stringify({
    kimlik, yapilan, reddedilen, islem, makine: require("os").hostname(), klasor: p.basename(k),
    makineli: kart.dugmeler(oge("a.stl", { ajan: "" }), "m1").map((b) => b.ad),
    kacisli: kart.govde({ liste: [oge("a.stl", { ajan: "<b>" })] }, "<m>"),
    komut: {
      ac: kart.komut("C:\\a b\\o'x.stl", "win32"), egik: kart.komut("C:\\a\u2019;calc;\\r.md", "win32"),
      exe: kart.komut("C:\\a\\kur.exe", "win32"), mac: kart.komut("/a/o'x.md", "darwin"), linux: kart.komut("/a/kur.sh", "linux"),
    },
    dugme: Object.fromEntries(liste.map((d) => [d.ad, kart.dugmeler(d).map((b) => b.ad)])),
    govde: gonderilen[0], sayfa: w.webview.html, secenek: w.webview.options,
    ayarsiz: kart.govde({ katalog: null, liste: [] }), bozuk: kart.govde(null),
  }));
})();
"""


@unittest.skipUnless(NODE, "node yok")
class TestCiktiKarti(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as k:
            for ad in ("a.stl", "b.blend", "r.md", "h.html", "kur.exe"):
                (Path(k) / ad).write_text("x", encoding="utf-8")
            r = subprocess.run([NODE, "-e", BETIK, str(EKLENTI), k], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.s = json.loads(r.stdout)

    def test_dugmeler_ture_gore(self):
        d = self.s["dugme"]
        ortak = ["Konum", "Klasörü aç", "Yolu kopyala", "Komutu kopyala", "Ajan: modelleme"]
        self.assertEqual(d["a.stl"], ["STL aç", *ortak])
        self.assertEqual(d["b.blend"], ["Blender aç", *ortak])
        self.assertEqual(d["r.md"], ["Rapor aç", *ortak])
        self.assertEqual(d["kur.exe"], ortak)
        self.assertEqual(d["yok.stl"], ["Yolu kopyala", "Ajan: modelleme"])
        self.assertEqual(self.s["makineli"][-2:], ["Komutu kopyala", "Makine: m1"])

    def test_kisi_islemi_tek_tik(self):
        islem = self.s["islem"]
        self.assertEqual(islem[:3], [["dis", self.s["klasor"]], ["pano", "modelleme"], ["pano", self.s["makine"]]])
        self.assertEqual(len(islem), 4)  # komut kopyalandı; düğmesi olmayan üç istek işlenmedi
        self.assertEqual(islem[3][0], "pano")
        self.assertIn(f"Makine: {self.s['makine']}", self.s["govde"])
        self.assertIn("Ajan: &lt;b&gt;", self.s["kacisli"])
        self.assertIn("Makine: &lt;m&gt;", self.s["kacisli"])

    def test_komut_tirnakli_ve_calistirilabiliri_acmaz(self):
        k = self.s["komut"]
        self.assertEqual(k["ac"], "Invoke-Item -LiteralPath 'C:\\a b\\o''x.stl'")
        self.assertEqual(k["egik"], "Invoke-Item -LiteralPath 'C:\\a\u2019\u2019;calc;\\r.md'")
        self.assertEqual(k["exe"], "Set-Location -LiteralPath 'C:\\a'")
        self.assertEqual(k["mac"], "open '/a/o'\\''x.md'")
        self.assertEqual(k["linux"], "cd '/a'")

    def test_tik_dogru_eylemi_yapar(self):
        self.assertEqual(self.s["yapilan"], [
            ["dis", "a.stl"], ["dis", "b.blend"], ["vscode.open", "r.md"], ["dis", "h.html"],
            ["revealFileInOS", "a.stl"], ["pano", "yok.stl"], ["uyari"]])

    def test_listede_ya_da_dugmede_olmayan_istek_islenmez(self):
        self.assertEqual(self.s["reddedilen"], 0)

    def test_govde_kacisli_ve_iki_bolum(self):
        g = self.s["govde"]
        self.assertIn("Ajan çıktıları (6)", g)
        self.assertIn("Koşu kayıtları (1)", g)
        self.assertIn("&lt;img&gt;.md", g)
        self.assertNotIn("<img>", g)
        self.assertIn("dosya yok", g)
        self.assertIn("Katalog ayarlı değil", self.s["ayarsiz"])
        self.assertIn("okunamadı", self.s["bozuk"])

    def test_gorunum_csp_ve_bildirim(self):
        self.assertEqual(self.s["kimlik"], "yh.ciktilar")
        self.assertIn("default-src 'none'", self.s["sayfa"])
        self.assertEqual(self.s["secenek"], {"enableScripts": True, "localResourceRoots": []})
        paket = json.loads((EKLENTI / "package.json").read_text(encoding="utf-8"))
        self.assertIn("yh.ciktilar", [v["id"] for v in paket["contributes"]["views"]["yh"]])
        self.assertIn("onView:yh.ciktilar", paket["activationEvents"])
        self.assertIn('require("./src/cikti").kaydet(', (EKLENTI / "extension.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
