# ruff: noqa: E501
"""Panelden kapı / soru cevabı: MOT-HRT-3e (kokpit düğmeleri, eklenti komutu, yh'ye yazılan kayıt, ayrıntıda onay)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def node(kod: str, *arg: str, girdi: str = "") -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], input=girdi, capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def komut(c: dict, kok: str = "K") -> list[str]:
    k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.cevapKomutu(process.argv[2],JSON.parse(process.argv[3]),'2026-11-27')))"
    return json.loads(node(k, str(EXT), kok, json.dumps(c)))


@unittest.skipUnless(NODE, "node yok")
class DugmeTest(unittest.TestCase):
    def test_kapi_ve_soru_dugmeleri(self) -> None:
        v = {"pano": {"kisiden": {"sayi": 2,
            "kapilar": [{"kod": "A-1", "baslik": "k", "neden": "kapı: kişi (el)"}],
            "sorular": [{"kod": "A-2", "soru": "S?", "secenek": ["a", "b"], "oneri": "a"}]}}}
        h = node("const {kokpitHtml}=require(process.argv[1]);process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))
        self.assertIn('data-tur="kapi" data-kod="A-1" data-yanit="onay"', h)
        self.assertIn('data-tur="kapi" data-kod="A-1" data-yanit="ret"', h)
        self.assertIn('data-tur="soru" data-kod="A-2" data-yanit="b"', h)
        self.assertIn('class="soz"', h)

    def test_onden_kapi_dugmesi(self) -> None:
        v = {"pano": {"kisiden": {"sayi": 0, "kapilar": [], "sorular": [], "onden": [
            {"kod": "A-9", "baslik": "b", "neden": "kapı: kişi (el)", "bekleme": "bekliyor: A-8", "soru": "Onaylansın mı?", "oneri": "onay"}]}}}
        h = node("const {kokpitHtml}=require(process.argv[1]);process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))
        self.assertIn("Önceden:", h)
        self.assertIn("öneri: onay", h)
        self.assertIn('data-tur="onden" data-kod="A-9" data-yanit="onay"', h)

    def test_soru_altinda_atlanan_maddeler(self) -> None:
        v = {"pano": {"kisiden": {"sayi": 1, "kapilar": [], "onden": [], "sorular": [
            {"kod": "A-2", "baslik": "b", "soru": "Hangisi?", "secenek": ["a", "b"], "oneri": "a",
             "atlanan": [{"kod": "A-3", "baslik": "Üç"}, {"kod": "A-4", "baslik": "Dört"}], "atlanan_sayi": 7}]}}}
        h = node("const {kokpitHtml}=require(process.argv[1]);process.stdout.write(kokpitHtml(JSON.parse(require('fs').readFileSync(0,'utf8'))))", str(JS), girdi=json.dumps(v))
        self.assertIn("Atlanan bağlı işler (7): A-3 Üç · A-4 Dört …", h)

    def test_komutlar(self) -> None:
        a = komut({"tur": "kapi", "kod": "A-1", "yanit": "onay", "soz": "olur, yap"}, "C:/x")
        self.assertEqual(a[:5], ["-3.12", "-m", "yolharitasi", "--kok", "C:/x"])
        self.assertEqual(a[5:9], ["ayarla", "A-1", "onay", "kişi 2026-11-27 panelden: olur, yap"])
        r = komut({"tur": "kapi", "kod": "A-1", "yanit": "ret", "soz": ""})
        self.assertEqual(r[6:8], ["A-1", "not"])
        c = komut({"tur": "soru", "kod": "A-2", "yanit": "b", "soz": ""})
        self.assertEqual(c[5:], ["cevap", "A-2", "b (panelden, 2026-11-27)"])
        self.assertIsNone(json.loads(node("const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.cevapKomutu('K',{tur:'x'},'d')))", str(EXT))))

    def test_panel_mesaji_yh_cagirir(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(){},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
ext.activate({subscriptions:[]},vscode,(k,args,cb)=>{cagri.push(args);cb(null,"","");});
vscode.ac();tut({cevap:{tur:"kapi",kod:"A-1",yanit:"onay",soz:"tamam"}});tut({ac:{tur:"madde",ref:"yok"}});
console.log(JSON.stringify(cagri));"""
        o = json.loads(node(betik, str(EXT)))
        self.assertEqual(len(o), 1)
        self.assertIn("ayarla", o[0])


class UctanUcaTest(KasaTesti):
    def _yh(self, args: list[str]) -> None:
        self.assertEqual(cli.main(["--kok", str(self.kok), *args[5:]]), 0)

    @unittest.skipUnless(NODE, "node yok")
    def test_kapi_onayi_ayrintida_gorunur(self) -> None:
        a = komut({"tur": "kapi", "kod": "BE-SES-5", "yanit": "onay", "soz": "yap gitsin"}, str(self.kok))
        self._yh(a)
        v = haritaveri.veri(self.ayar, self.harita())
        onay = v["ayrinti"]["BE-SES-5"]["onay"]
        self.assertIn("kişi", onay)
        self.assertIn("panelden", onay)
        self.assertRegex(onay, r"\d{4}-\d{2}-\d{2}")
        self.assertIn("2026-11-27", onay)  # test tarihi sabit: gerçek tarih değil, düğmenin yazdığı
        self.assertIn("yap gitsin", onay)
        self.assertNotIn("BE-SES-5", [m["kod"] for m in v["pano"]["kisiden"]["kapilar"]])

    @unittest.skipUnless(NODE, "node yok")
    def test_soru_cevabi_karar_olur(self) -> None:
        h = self.harita()
        soru = next(m for m in h.maddeler.values() if m.kutu == "?")
        a = komut({"tur": "soru", "kod": soru.kod, "yanit": "evet", "soz": "her ajanda"}, str(self.kok))
        self._yh(a)
        self.assertNotEqual(self.harita().madde(soru.id).kutu, "?")
        kd = list((self.kok / "yol-haritasi" / "kararlar").glob("K-*.md"))
        self.assertTrue(any("her ajanda (panelden, " in d.read_text(encoding="utf-8") for d in kd))


if __name__ == "__main__":
    unittest.main()
