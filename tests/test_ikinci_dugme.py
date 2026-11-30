# ruff: noqa: E501
"""MOT-KOS-41e: kokpit "Ajan başlat" düğmesi: denetim (red / uyarı) ve terminale `claude "/yh-ikinci KOD"`."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import ikinci, islem, kos, sahiplik
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")


def node(kod: str, *arg: str) -> str:
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


class DenetimTesti(KasaTesti):
    def test_canli_is_yoksa_temiz(self) -> None:
        r = ikinci.denetle(self.harita(), "be-ses-3")
        self.assertEqual((r["red"], r["uyari"]), ([], []))

    def test_ayni_madde_ve_ust_red(self) -> None:
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        self.assertIn("zaten yapılıyor", ikinci.denetle(self.harita(), "ui-ajn-2b")["red"][0])
        self.assertIn("üst maddesi", ikinci.denetle(self.harita(), "ui-ajn-2")["red"][0])
        self.assertTrue(ikinci.denetle(self.harita(), "yok-9")["red"])
        self.assertTrue(ikinci.denetle(self.harita(), "be-ses-1")["red"], "biten madde başlatılmaz")

    def test_alan_ve_bagimlilik_uyari(self) -> None:
        islem.basla(self.ayar, "be-ses-2", oturum="A")
        r = ikinci.denetle(self.harita(), "be-ses-3")
        self.assertEqual(r["red"], [])
        self.assertIn("aynı alan", r["uyari"][0])
        r = ikinci.denetle(self.harita(), "ui-ajn-1b")
        self.assertEqual(r["red"], [])
        self.assertTrue(any("bağlı" in u for u in r["uyari"]), r)

    def test_ortak_dosya_uyari(self) -> None:
        yeni = islem.ekle(self.ayar, "GUV-ONY", "Ses ayarını okur", alanlar={"dosyalar": "çekirdek/"})
        islem.basla(self.ayar, "be-ses-3", zorla=True, oturum="A")
        r = ikinci.denetle(self.harita(), yeni)
        self.assertEqual(r["red"], [])
        self.assertTrue(any("ortak dosya" in u for u in r["uyari"]), r)


class BaslatTesti(KasaTesti):
    """MOT-KOS-41a: `yh ikinci KOD [--onay]`: red 1, onaysız UYARI 2 (başlatmaz), temiz / onaylı 0 ve bu oturumda [/]."""

    def test_temiz_baslar(self) -> None:
        cikis, yazi, _ = ikinci.baslat(self.ayar, "guv-ony-1", oturum="B")
        self.assertEqual(cikis, 0, yazi)
        self.assertEqual(self.harita().madde("guv-ony-1").kutu, "/")

    def test_red_baslatmaz(self) -> None:
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        cikis, yazi, _ = ikinci.baslat(self.ayar, "ui-ajn-2", onay=True, oturum="B")
        self.assertEqual(cikis, 1)
        self.assertTrue(yazi.startswith("RED"), yazi)
        self.assertEqual(self.harita().madde("ui-ajn-2").kutu, " ")

    def test_uyari_onaysiz_durur_onayla_baslar(self) -> None:
        yeni = islem.ekle(self.ayar, "UI-AJN", "Kart sırası kaydedilir")
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        cikis, yazi, _ = ikinci.baslat(self.ayar, yeni, oturum="B")
        self.assertEqual(cikis, 2)
        self.assertIn("aynı alan", yazi)
        self.assertIn("--onay", yazi)
        self.assertEqual(self.harita().madde(yeni).kutu, " ")
        cikis, yazi, _ = ikinci.baslat(self.ayar, yeni, onay=True, oturum="B")
        self.assertEqual(cikis, 0, yazi)
        self.assertIn("onaylı uyarı", yazi)
        self.assertEqual(self.harita().madde(yeni).kutu, "/")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "/", "canlı iş yerinde kalır")

    def test_cli_cikis_kodlari(self) -> None:
        from yolharitasi import cli

        yeni = islem.ekle(self.ayar, "UI-AJN", "Kart sırası kaydedilir")
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        kok = ["--kok", str(self.kok)]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main([*kok, "ikinci", yeni, "--denetle"]), 0)
            self.assertEqual(cli.main([*kok, "ikinci", yeni]), 2)
            self.assertEqual(cli.main([*kok, "ikinci", "ui-ajn-2"]), 1)


class CanliKosuTesti(KasaTesti):
    """MOT-KOS-41c: canlı koşu sürerken ikinci sohbette ID'siz basla / kos sonraki reddedilir; sürücünün seçimi ikinci
    işi ve onunla çakışanı geçer."""

    def test_idsiz_basla_reddedilir_idli_baslar(self) -> None:
        kos.canli_surucu(self.ayar, os.getppid(), kip="kos")  # yaşayan başka süreç: sürücü
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": ""}):
            with self.assertRaises(YhHata) as hata:
                islem.basla(self.ayar, oturum="B")
            self.assertIn("yh ikinci", str(hata.exception))
            self.assertEqual(self.harita().madde("be-ses-2").kutu, " ", "sıradaki iş sürücüye kalır")
            self.assertEqual(islem.basla(self.ayar, "ui-ajn-2b", oturum="B").kutu, "/", "ID'li başlatma serbest")

    def test_surucunun_alt_oturumu_idsiz_baslar(self) -> None:
        kos.canli_surucu(self.ayar, os.getppid(), kip="kos")
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}):
            self.assertEqual(islem.basla(self.ayar, oturum="S").kod, "BE-SES-2")

    def test_idsiz_basla_canli_kosu_yokken_serbest(self) -> None:
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": ""}):
            self.assertEqual(islem.basla(self.ayar, oturum="B").kod, "BE-SES-2")

    def test_kos_sonraki_ikinci_sohbette_reddedilir(self) -> None:
        kos.canli_surucu(self.ayar, os.getppid(), kip="kos")
        p = kos.sonraki(self.ayar, baglam_denetle=False)
        self.assertTrue(p.startswith("DUR"), p)
        self.assertIn("sürücü", p)
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")

    def test_kos_sonraki_sohbet_kosusunda_ikinci_sohbet_reddedilir(self) -> None:
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "aaaa1111-oturum"}):
            self.assertTrue(kos.sonraki(self.ayar, baglam_denetle=False).startswith("PAKET"))
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "bbbb2222-oturum", "YH_KOS_SURUCU": ""}):
            p = kos.sonraki(self.ayar, baglam_denetle=False)
            self.assertTrue(p.startswith("DUR") and "başka sohbette" in p, p)
            with self.assertRaises(YhHata):
                islem.basla(self.ayar)

    def test_surucu_ikinci_isi_gecer(self) -> None:
        cikis, yazi, _ = ikinci.baslat(self.ayar, "be-ses-2", oturum="B")
        self.assertEqual(cikis, 0, yazi)
        m, neden = sahiplik.sec(self.ayar, self.harita(), otomatik=True, oturum="S")
        self.assertEqual((m.kod if m else None, neden), ("UI-AJN-2b", None))

    def test_surucu_ikinci_isle_cakisani_gecer(self) -> None:
        """İkinci iş BE-SES alanında: sürücü aynı alandaki sıradaki maddeyi (alan çakışması) de almaz."""
        yeni = islem.ekle(self.ayar, "BE-SES", "Ses kaydı sıkıştırılır")
        cikis, yazi, _ = ikinci.baslat(self.ayar, yeni, oturum="B")
        self.assertEqual(cikis, 0, yazi)
        m, neden = sahiplik.sec(self.ayar, self.harita(), otomatik=True, oturum="S")
        self.assertEqual((m.kod if m else None, neden), ("UI-AJN-2b", None), "BE-SES-2 aynı alanda: geçilir")
        p = kos.sonraki(self.ayar, baglam_denetle=False)
        self.assertIn("UI-AJN-2b", p.splitlines()[0])
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")


@unittest.skipUnless(NODE, "node yok")
class KokpitTesti(unittest.TestCase):
    def test_karar_red_uyari_onay(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.ikinciKarar(JSON.parse(process.argv[2]),process.argv[3])))"

        def f(c: object, cikti: str) -> dict[str, object]:
            return json.loads(node(k, str(EXT), json.dumps(c), cikti))  # type: ignore[no-any-return]

        temiz = json.dumps({"kod": "A-1", "red": [], "uyari": []})
        uyari = json.dumps({"kod": "A-1", "red": [], "uyari": ["X ile aynı alan"]})
        red = json.dumps({"kod": "A-1", "red": ["üst"], "uyari": ["u"]})
        self.assertEqual(f({"kod": "A-1"}, temiz)["metin"], 'claude "/yh-ikinci A-1"')
        self.assertFalse(f({"kod": "A-1"}, red)["ok"])
        o = f({"kod": "A-1"}, uyari)
        self.assertEqual((o["ok"], o["onayGerek"]), (False, True))
        self.assertEqual(f({"kod": "A-1", "onay": True}, uyari)["metin"], 'claude "/yh-ikinci A-1 --onay"')
        self.assertFalse(f({"kod": "A-1"}, "bozuk")["ok"])

    def test_komut_dogrulama(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.ikinciDenetimKomutu('K',JSON.parse(process.argv[2]))))"
        self.assertEqual(json.loads(node(k, str(EXT), '{"kod":"MOT-KOS-41e"}'))[-3:], ["MOT-KOS-41e", "--denetle", "--json"])
        for kotu in ('{"kod":"A; rm"}', '{"kod":"--x"}', '{"kod":""}', "null"):
            self.assertIsNone(json.loads(node(k, str(EXT), kotu)))

    def test_panel_mesaji_denetler_ve_terminale_yazar(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const gonder=[],post=[],cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createTerminal:(o)=>({show(){},sendText:(m,c)=>gonder.push([o.cwd,m,c])}),
createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage:(x)=>post.push(x),onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
const yanit={"A-1":{kod:"A-1",red:[],uyari:[]},"B-1":{kod:"B-1",red:["üst"],uyari:[]},"C-1":{kod:"C-1",red:[],uyari:["aynı alan"]}};
ext.activate({subscriptions:[]},vscode,(k,args,cb)=>{cagri.push(args.slice(-3,-2)[0]);const o=yanit[args[args.length-3]];if(o)cb(o.red.length?{code:1}:null,JSON.stringify(o),"");else cb(null,"","");});
vscode.ac();
tut({ikinci:{kod:"A-1"}});tut({ikinci:{kod:"B-1"}});tut({ikinci:{kod:"C-1"}});tut({ikinci:{kod:"C-1",onay:true}});tut({ikinci:{kod:"x; y"}});
console.log(JSON.stringify({gonder,post:post.filter(p=>p.ikincisonuc).map(p=>[p.ikincisonuc.kod,p.ikincisonuc.ok])}));"""
        o = json.loads(node(betik, str(EXT)))
        self.assertEqual(o["gonder"], [["K", 'claude "/yh-ikinci A-1"', False], ["K", 'claude "/yh-ikinci C-1 --onay"', False]])
        self.assertEqual(o["post"], [["A-1", True], ["B-1", False], ["C-1", False], ["C-1", True], ["x; y", False]])

    def test_sayfa_dugme_ve_sonuc_baglantisi(self) -> None:
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        js = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        self.assertIn('classList.contains("ikincibaslat")', h)
        self.assertIn("postMessage({ ikinci:", h)
        self.assertIn("d.ikincisonuc", h)
        self.assertIn("ikincibaslat", js)


if __name__ == "__main__":
    unittest.main()
