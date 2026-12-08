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
        self.assertIn("Çalışan ajan", h)
        self.assertIn("Koşu çalışmıyor", h)

    @unittest.skipUnless(NODE, "node yok")
    def test_kenar_beklenen_metni(self):
        """Senden beklenen: sayı yerine sorunun ve onay bekleyen işin kendisi; 5'ten fazlası sayıyla anılır."""
        soru = [{"kod": "A-1", "baslik": "kod adı", "soru": "Laptop <açık> mı?"}]
        kapi = [{"kod": "B-2", "baslik": "b", "sade": "Yedeği silmek", "neden": "kapı: kişi (elle oturum)"}]
        cok = [{"kod": f"C-{i}", "baslik": "c", "soru": f"soru {i}"} for i in range(7)]
        girdi = [{"sayi": 2, "sorular": soru, "kapilar": kapi}, {"sayi": 7, "sorular": cok, "kapilar": []}, {"sayi": 0}, None]
        kod = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(JSON.parse(process.argv[2]).map(e.kenarBeklenen)))"
        r = subprocess.run([NODE, "-e", kod, str(EKL / "extension.js"), json.dumps(girdi)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        iki, yedi, sifir, yok = json.loads(r.stdout)
        self.assertIn('data-kod="A-1"', iki)
        self.assertIn("Laptop &lt;açık&gt; mı?", iki)
        self.assertIn("Onayın gerekiyor: Yedeği silmek", iki)
        self.assertNotIn("seni bekliyor", iki)
        self.assertIn("soru 4", yedi)
        self.assertNotIn("soru 5", yedi)
        self.assertIn("+2 tane daha", yedi)
        self.assertEqual([sifir, yok], ["<div>Seni bekleyen yok</div>"] * 2)

    def test_kenar_canli_ajan(self):
        """MOT-HRT-28e: kenar kokpitte çalışan ajanın işi, süresi, adımları; durunca son çıkış."""
        kod = ("const e=require(process.argv[1]);const c={canli:true,kod:'A-1',baslik:'İş <x>',model:'opus',baslangic:100,adim:4,"
               "adimlar:[{saat:'10:00:01',arac:'Read',ayrinti:''},{saat:'10:00:09',arac:'Bash',ayrinti:'testler'}]};"
               "process.stdout.write(e.kenarCanli(c,{},190)+'|'+e.kenarCanli(null,{son_cikis:{zaman:'2026-11-28T17:08:52',neden:'DUR plan bitti'}},0))")
        r = subprocess.run([NODE, "-e", kod, str(EKL / "extension.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        canli, durdu = r.stdout.split("|")
        self.assertIn("<b>A-1</b> İş &lt;x&gt;", canli)
        self.assertIn("ajan opus · 1 dk 30 sn · 4 adım", canli)
        self.assertLess(canli.index("Bash"), canli.index("Read"), "en yeni adım üstte")
        self.assertIn("Son çıkış 17:08: plan bitti", durdu)


if __name__ == "__main__":
    unittest.main()
