# ruff: noqa: E501
"""Eklenti gelen kutusu, bildirime gitme ve proje sohbeti sınamaları (sahte vscode, node)."""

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


SAHTE = r"""
const ext = require(process.argv[1]);
const ana = process.argv[2], p1 = process.argv[3];
const liste = [{ ad: "onur", kok: p1, grup: "projeler", kurulu: true, yuzde: 40, biten: 4, toplam: 10, yarim: [], soru: 0 }];
const kutu = { toplam: 1, calisanlar: [], bildirimler: [{ kimlik: "sohbet:onur:a-1", proje: "onur", kok: p1, grup: "projeler", tur: "sohbet", kod: "", baslik: "Yanıt geldi", ozet: "<b>bitti</b>" }] };
const sohbet = { oturum_id: "s-1", motor: "claude", durum: "hazir", guncelleme: 0, okunmamis: 0, mesajlar: [{ rol: "ajan", metin: "<script>x</script>" }] };
let kenarHtml = "", kenarAl = null;
const iletiler = [], cagrilar = [], komutlar = [], zil = { text: "", show() {}, hide() {} };
const state = {};
const vscode = {
  Uri: { file: (x) => x }, ViewColumn: { Beside: 2 }, RelativePattern: function (b, d) { this.desen = d; },
  workspace: {
    workspaceFolders: [{ uri: { fsPath: ana } }], getConfiguration: () => ({ get: () => undefined }),
    createFileSystemWatcher: () => ({ onDidChange() {}, onDidCreate() {}, onDidDelete() {}, dispose() {} }),
  },
  window: {
    showWarningMessage() {}, showInformationMessage() {},
    createStatusBarItem: () => zil,
    registerWebviewViewProvider: (id, p) => {
      p.resolveWebviewView({ webview: { options: {}, set html(v) { kenarHtml = v; }, get html() { return kenarHtml; }, onDidReceiveMessage(f) { kenarAl = f; }, postMessage(m) { iletiler.push(m); } } });
      return { dispose() {} };
    },
  },
  commands: { registerCommand: () => ({ dispose() {} }), executeCommand: (...a) => komutlar.push(a) },
};
const calistir = (k, a, cb) => {
  cagrilar.push({ k, a });
  const out = a.includes("bildirim") ? JSON.stringify(kutu) : a.includes("sohbet") ? JSON.stringify(sohbet) : a.includes("proje") ? JSON.stringify(liste) : "";
  setTimeout(() => cb(null, out, ""), 5);
};
const ctx = { subscriptions: [], workspaceState: { get: (k) => state[k], update: (k, v) => { state[k] = v; } } };
ext.activate(ctx, vscode, calistir);
const govde = () => iletiler.filter((m) => typeof m.govde === "string").pop().govde;
const bekle = () => new Promise((r) => setTimeout(r, 40));
(async () => {
  await bekle();
  const ilk = govde(), zilIlk = zil.text;
  kenarAl({ komut: "bildirimeGit", ad: "onur", kod: "", tur: "sohbet", kok: "C:/sahte" });
  await bekle();
  const gecis = state["yh.aktifKok"], sonra = govde();
  kenarAl({ komut: "sohbetGonder", proje: "Ana", metin: "yanlış proje" });
  kenarAl({ komut: "sohbetGonder", proje: "onur", metin: "--merhaba", motor: "claude" });
  await bekle();
  const gonderilen = cagrilar.filter((c) => c.a.includes("gonder"));
  ctx.subscriptions.forEach((s) => s && s.dispose && s.dispose());
  console.log(JSON.stringify({ ilk, sonra, zilIlk, gecis, gonderilen, sayfa: kenarHtml }));
  process.exit(0);
})();
"""


@unittest.skipUnless(NODE, "node yok")
class EklentiBildirimSohbetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.d)
        self.ana = self.d / "ana"
        self.p1 = self.d / "p1"
        for p, ek in ((self.ana, '\n[[motor]]\nad = "onur"\nkok = "../p1"\ngrup = "projeler"\n'), (self.p1, "")):
            (p / "yol-haritasi" / "_durum").mkdir(parents=True)
            (p / ".yolharitasi.toml").write_text(f'[proje]\nad = "{"Ana" if ek else "onur"}"\n{ek}', encoding="utf-8")
            (p / "yol-haritasi" / "_durum" / "harita.json").write_text('{"pano": {}}', encoding="utf-8")

    def test_gelen_kutusu_gecis_ve_gonderme(self) -> None:
        r = json.loads(node(SAHTE, str(EXT), self.ana.as_posix(), self.p1.as_posix()))
        self.assertIn("Gelen Kutusu (1)", r["ilk"])
        self.assertIn("&lt;b&gt;bitti", r["ilk"])
        self.assertNotIn("<script>x", r["ilk"])
        self.assertEqual(r["zilIlk"], "🔔 1")
        self.assertEqual(r["gecis"], self.p1.as_posix(), "kök iletiden değil kendi listemizden")
        self.assertIn("Proje sohbeti · onur", r["sonra"])
        self.assertEqual(len(r["gonderilen"]), 1, "başka projede yazılmış taslak gönderilmez")
        self.assertEqual(r["gonderilen"][0]["k"], self.p1.as_posix())
        self.assertEqual(r["gonderilen"][0]["a"][-3:], ["--", "gonder", "--merhaba"])

    def test_sayfa_betigi_gecerli_ve_taslak_korunur(self) -> None:
        r = json.loads(node(SAHTE, str(EXT), self.ana.as_posix(), self.p1.as_posix()))
        sayfa = r["sayfa"]
        betik = sayfa[sayfa.index("<script") : sayfa.rindex("</script>")].split(">", 1)[1]
        yol = self.d / "betik.js"
        yol.write_text(betik, encoding="utf-8")
        node("new Function(require('fs').readFileSync(process.argv[1],'utf8'))", str(yol))
        self.assertIn("sohbetGonder", betik)
        self.assertIn("setState", betik)


@unittest.skipUnless(NODE, "node yok")
class ModelZinciriTesti(unittest.TestCase):
    """Panel: hangi model hangi işi yaptı, devir zinciri ve model iş günlüğü."""

    def test_zincir_ve_gunluk_gorunur(self) -> None:
        kod = (
            "const B=require(process.argv[1]);"
            "const s=B.sohbetOzet(JSON.stringify({mesajlar:[{rol:'ajan',metin:'tamam',denemeler:["
            "{ok:false,is:'kod_yazma',motor:'claude',model:'opus',hata:'limit'},"
            "{ok:true,is:'kod_yazma',motor:'gemini',model:'neon',sure_sn:3}]}],"
            "gunluk:[{zaman:'2026-12-19T12:00:00',is:'ozetle',motor:'qwen4',ok:true,okudu:'<b>x</b>',sonuc:'y'}]}));"
            "process.stdout.write(B.sohbetBolumuHtml(s,'P',false));"
        )
        html = node(kod, str(EXT.parent / "src" / "bildirim" / "index.js"))
        for parca in ("claude/opus", "yapamadı: limit", "devredildi", "gemini/neon", "Model iş günlüğü", "Okudu:", "&lt;b&gt;x"):
            self.assertIn(parca, html)


if __name__ == "__main__":
    unittest.main()
