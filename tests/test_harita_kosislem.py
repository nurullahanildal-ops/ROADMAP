# ruff: noqa: E501
"""Koşu sonu dört düğme eklenti akışı: MOT-HRT-34b (beyaz liste, öneri -> onay penceresi -> uygula, sürücü canlıyken ret)."""
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")
TABAN = ["-3.12", "-m", "yolharitasi", "--kok", "K"]


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


# Sahte VS Code: onay penceresi `secim` döner; calistir öneriye `oneriHata` ise hata verir.
BETIK = r"""
const ext=require(process.argv[1]);const kok=process.argv[2];const ayar=JSON.parse(process.argv[3]);
let tut=null;const cagri=[],pencere=[],uyari=[],gelen=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:kok}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(m,o,d){if(o&&o.modal){pencere.push([m,o.detail,d]);return Promise.resolve(ayar.secim);}uyari.push(m);},showInformationMessage(){},
createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(x){if(x.kosislemsonuc)gelen.push(x.kosislemsonuc);},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{cagri.push(a.slice(5));
  if(a.includes("oneri")&&ayar.oneriHata)cb(new Error("x"),"","öneri bozuk");else cb(null,a.includes("oneri")?"2 madde, 1 sahipsiz":"tamam","");});
global.ac();tut({kosislem:{ad:ayar.ad}});
setTimeout(()=>process.stdout.write(JSON.stringify({cagri,pencere,uyari,gelen})),50);
"""


@unittest.skipUnless(NODE, "node yok")
class KosIslemTest(unittest.TestCase):
    def kur(self, kok: str, **ayar: object) -> dict:
        try:
            return json.loads(node(BETIK, str(EXT), kok, json.dumps(ayar)))
        except AssertionError as h:
            self.fail(f"activate sınaması çalışmadı: {h}")

    def test_komut_kurucu_beyaz_liste(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(JSON.parse(process.argv[2]).map(x=>e.kosIslemKomutu('K',x[0],x[1]))))"
        girdi = [["commit", "oneri"], ["commit", "uygula"], ["birlestir", "uygula"], ["push", "oneri"], ["depo", "uygula"], ["depo", "oneri"],
                 ["commit", "--force"], ["push; rm -rf", "uygula"], ["constructor", "oneri"], ["__proto__", "uygula"], ["push", ""]]
        c = json.loads(node(k, str(EXT), json.dumps(girdi)))
        self.assertEqual(c[:5], [TABAN + ["commit", "oneri"], TABAN + ["commit", "uygula"], TABAN + ["birlestir", "uygula"],
                                 TABAN + ["push", "oneri"], TABAN + ["depo", "ac"]])
        self.assertEqual(c[5:], [None] * 6)

    def test_onay_penceresi_oneriyi_gosterir_onaylaninca_uygular(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            r = self.kur(t, ad="commit", secim="Commit et")
        self.assertEqual(r["cagri"], [["commit", "oneri"], ["commit", "uygula"], ["uret"]], "uygulamadan sonra harita yenilenir")
        self.assertEqual(len(r["pencere"]), 1)
        self.assertIn("2 madde, 1 sahipsiz", r["pencere"][0][1])
        self.assertEqual(r["pencere"][0][2], "Commit et")
        self.assertTrue(r["gelen"][-1]["ok"])

    def test_vazgecince_hicbir_sey_yazilmaz(self) -> None:
        for secim in (None, "başka"):
            with tempfile.TemporaryDirectory() as t:
                r = self.kur(t, ad="push", secim=secim)
            self.assertEqual(r["cagri"], [["push", "oneri"]])
            self.assertFalse(r["gelen"][-1]["ok"])

    def test_oneri_hatasinda_pencere_acilmaz(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            r = self.kur(t, ad="birlestir", secim="Ana dala birleştir", oneriHata=True)
        self.assertEqual(r["cagri"], [["birlestir", "oneri"]])
        self.assertEqual(r["pencere"], [])
        self.assertTrue(any("önerisi alınamadı" in u for u in r["uyari"]))

    def test_depo_onerisiz_onayla_ac(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            r = self.kur(t, ad="depo", secim="Özel depo aç")
        self.assertEqual(r["cagri"], [["depo", "ac"], ["uret"]])
        self.assertEqual(len(r["pencere"]), 1)

    def test_bilinmeyen_ad_yok_sayilir(self) -> None:
        for ad in ("rm", "constructor", ""):
            with tempfile.TemporaryDirectory() as t:
                r = self.kur(t, ad=ad, secim="x")
            self.assertEqual((r["cagri"], r["pencere"], r["gelen"]), ([], [], []))

    def test_surucu_canliyken_ret(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "yol-haritasi" / "_durum"
            d.mkdir(parents=True)
            (d / "kos_canli.json").write_text(json.dumps({"surucu": {"pid": os.getpid()}, "guncelleme": time.time()}), encoding="utf-8")
            r = self.kur(t, ad="commit", secim="Commit et")
        self.assertEqual((r["cagri"], r["pencere"]), ([], []))
        self.assertTrue(any("koşu sürüyor" in u for u in r["uyari"]))
        self.assertFalse(r["gelen"][-1]["ok"])

    def test_html_tiklama_ve_sonuc(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn('classList.contains("kosdugme")', h)
        self.assertIn("postMessage({ kosislem: { ad: t.getAttribute(\"data-islem\") } })", h)
        self.assertIn("d.kosislemsonuc", h)


if __name__ == "__main__":
    unittest.main()
