# ruff: noqa: E501
"""MOT-KOS-41e: kokpit "Ajan başlat" düğmesi: denetim (red / uyarı); terminal yok, madde canlı koşuda (`--kos`)."""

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

        temiz = json.dumps({"kod": "A-1", "red": [], "uyari": [], "cikis": 0, "metin": "Koşu başladı: A-1 ilk iş", "surucu": "basladi"})
        uyari = json.dumps({"kod": "A-1", "red": [], "uyari": ["X ile aynı alan"], "cikis": 2, "metin": "UYARI"})
        onayli = json.dumps({"kod": "A-1", "red": [], "uyari": ["X ile aynı alan"], "cikis": 0, "metin": "A-1 sıranın önüne alındı"})
        red = json.dumps({"kod": "A-1", "red": ["üst"], "uyari": ["u"], "cikis": 1})
        o = f({"kod": "A-1"}, temiz)
        self.assertEqual((o["ok"], o["metin"], o["surucu"]), (True, "Koşu başladı: A-1 ilk iş", "basladi"))
        self.assertFalse(f({"kod": "A-1"}, red)["ok"])
        o = f({"kod": "A-1"}, uyari)
        self.assertEqual((o["ok"], o["onayGerek"]), (False, True))
        self.assertTrue(f({"kod": "A-1", "onay": True}, onayli)["ok"])
        self.assertFalse(f({"kod": "A-1"}, "bozuk")["ok"])

    def test_komut_dogrulama(self) -> None:
        k = "const e=require(process.argv[1]);process.stdout.write(JSON.stringify(e.ikinciKomutu('K',JSON.parse(process.argv[2]))))"
        self.assertEqual(json.loads(node(k, str(EXT), '{"kod":"MOT-KOS-41e"}'))[-4:], ["ikinci", "MOT-KOS-41e", "--kos", "--json"])
        self.assertEqual(json.loads(node(k, str(EXT), '{"kod":"A-1","onay":true}'))[-3:], ["--kos", "--onay", "--json"])
        for kotu in ('{"kod":"A; rm"}', '{"kod":"--x"}', '{"kod":""}', "null"):
            self.assertIsNone(json.loads(node(k, str(EXT), kotu)))

    def test_panel_mesaji_kosuyu_baslatir_terminal_acmaz(self) -> None:
        betik = r"""
const ext=require(process.argv[1]);let tut=null;const term=[],post=[],cagri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(){},createTerminal:(o)=>{term.push(o);return {show(){},sendText(){}};},
createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage:(x)=>post.push(x),onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{vscode.ac=f;}}};
const yanit={"A-1":{kod:"A-1",red:[],uyari:[],cikis:0,metin:"Koşu başladı: A-1 ilk iş"},"B-1":{kod:"B-1",red:["üst"],uyari:[],cikis:1},
"C-1":{kod:"C-1",red:[],uyari:["aynı alan"],cikis:2}};
ext.activate({subscriptions:[]},vscode,(k,args,cb,pl,sec)=>{const i=args.indexOf("ikinci");if(i<0){cb(null,"","");return;}
cagri.push([args.slice(i),(sec||{}).sure||0]);let o=yanit[args[i+1]];if(o&&args.includes("--onay"))o=Object.assign({},o,{cikis:0,metin:"onaylı"});
if(o)cb(o.cikis?{code:o.cikis}:null,JSON.stringify(o),"");else cb(null,"","");});
vscode.ac();
tut({ikinci:{kod:"A-1"}});tut({ikinci:{kod:"B-1"}});tut({ikinci:{kod:"C-1"}});tut({ikinci:{kod:"C-1",onay:true}});tut({ikinci:{kod:"x; y"}});
console.log(JSON.stringify({term,cagri,uzun:ext.UZUN_SURE,post:post.filter(p=>p.ikincisonuc).map(p=>[p.ikincisonuc.kod,p.ikincisonuc.ok,!!p.ikincisonuc.onayGerek])}));"""
        o = json.loads(node(betik, str(EXT)))
        self.assertEqual(o["term"], [], "terminal açılmaz, komut yazılmaz")
        self.assertEqual(o["post"], [["A-1", True, False], ["B-1", False, False], ["C-1", False, True], ["C-1", True, False], ["x; y", False, False]])
        self.assertEqual(o["cagri"][0], [["ikinci", "A-1", "--kos", "--json"], o["uzun"]])
        self.assertIn("--onay", o["cagri"][3][0])

    def test_plan_ve_kos_baslat_komutlari(self) -> None:
        k = (
            "const e=require(process.argv[1]);process.stdout.write(JSON.stringify([e.planKomutu('K','MOT-PRJ-7'),e.planKomutu('K','a; rm'),"
            "e.planYolu('var: C:/x/planlar/MOT-PRJ-7-a.md'),e.planYolu('çıktı\\nacildi: x\\naçıldı: /k/planlar/B-1-b.md'),e.planYolu('hata'),e.kosBaslatKomutu('K')]))"
        )
        o = json.loads(node(k, str(EXT)))
        self.assertEqual(o[0][-2:], ["plan", "MOT-PRJ-7"])
        self.assertIsNone(o[1])
        self.assertEqual(o[2], {"yol": "C:/x/planlar/MOT-PRJ-7-a.md", "yeni": False})
        self.assertEqual(o[3]["yeni"], True)
        self.assertIsNone(o[4])
        self.assertEqual(o[5][-4:], ["kos", "devret", "--kip", "gece"])

    def test_sayfa_dugme_ve_sonuc_baglantisi(self) -> None:
        h = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        js = (KOK / "harita" / "kokpit.js").read_text(encoding="utf-8")
        self.assertIn('classList.contains("ikincibaslat")', h)
        self.assertIn("postMessage({ ikinci:", h)
        self.assertIn("d.ikincisonuc", h)
        self.assertIn("ikincibaslat", js)


class KosaVerTesti(KasaTesti):
    """Kokpit Ajan başlat (`yh ikinci KOD --kos`): madde sıranın önüne, dur isteği kalkar, sürücü yoksa devret."""

    def _devret(self, cagri: list[str], yanit: str = "DEVREDİLDİ pid 1"):
        def f(ayar: object, kip: str = "") -> str:
            cagri.append(kip)
            return yanit
        return f

    def test_one_alir_ve_kosuyu_baslatir(self) -> None:
        from yolharitasi import olay
        from yolharitasi.sira import sirala

        self.assertNotEqual(sirala(self.harita(), True)[0].id, "ui-ajn-2b")
        kos.dur_isareti(self.ayar).write_text("kisi", encoding="utf-8")
        cagri: list[str] = []
        cikis, yazi, r = ikinci.kosa_ver(self.ayar, "UI-AJN-2b", devret=self._devret(cagri))
        self.assertEqual(cikis, 0, yazi)
        self.assertEqual(cagri, ["gece"])
        self.assertEqual(r["surucu"], "basladi")
        self.assertIn("Koşu başladı", yazi)
        self.assertEqual(sirala(self.harita(), True)[0].id, "ui-ajn-2b", "panelden başlatılan en önde")
        self.assertFalse(kos.dur_isareti(self.ayar).exists(), "kişinin tıkı eski dur isteğini kaldırır")
        self.assertTrue(any(o.get("olay") == "ajan_baslat" and o.get("madde") == "ui-ajn-2b" for o in olay.oku(self.ayar.durum_dizini)))
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, " ", "kutuya sürücü dokunur, panel değil")

    def test_surucu_suruyorsa_one_alir(self) -> None:
        cagri: list[str] = []
        cikis, yazi, r = ikinci.kosa_ver(self.ayar, "ui-ajn-2b", devret=self._devret(cagri, "ZATEN SÜRÜYOR pid 9"))
        self.assertEqual((cikis, r["surucu"]), (0, "suruyordu"))
        self.assertIn("ilk boş yuvada", yazi)

    def test_ust_madde_yapraklarini_one_alir(self) -> None:
        from yolharitasi.sira import sirala

        cikis, yazi, _ = ikinci.kosa_ver(self.ayar, "ui-ajn-2", devret=self._devret([]))
        self.assertEqual(cikis, 0, yazi)
        self.assertEqual(sirala(self.harita(), True)[0].id, "ui-ajn-2b")

    def test_red_ve_onaysiz_uyari_baslatmaz(self) -> None:
        cagri: list[str] = []
        islem.basla(self.ayar, "ui-ajn-2b", oturum="A")
        self.assertEqual(ikinci.kosa_ver(self.ayar, "ui-ajn-2", devret=self._devret(cagri))[0], 1)
        yeni = islem.ekle(self.ayar, "UI-AJN", "Kart sırası kaydedilir")
        self.assertEqual(ikinci.kosa_ver(self.ayar, yeni, devret=self._devret(cagri))[0], 2)
        self.assertEqual(cagri, [])
        self.assertEqual(ikinci.kosa_ver(self.ayar, yeni, onay=True, devret=self._devret(cagri))[0], 0)
        self.assertEqual(cagri, ["gece"])

    def test_kisi_kapisindaki_is_red(self) -> None:
        cikis, yazi, _ = ikinci.kosa_ver(self.ayar, "guv-ony-1", devret=self._devret([]))
        self.assertEqual(cikis, 1)
        self.assertIn("koşu bu işi alamaz", yazi)

    def test_cli_json(self) -> None:
        from yolharitasi import cli

        with mock.patch.object(kos, "devret", self._devret([])):
            b = io.StringIO()
            with redirect_stdout(b):
                self.assertEqual(cli.main(["--kok", str(self.kok), "ikinci", "ui-ajn-2b", "--kos", "--json"]), 0)
        o = json.loads(b.getvalue().strip().splitlines()[-1])
        self.assertEqual((o["cikis"], o["red"], o["surucu"]), (0, [], "basladi"))
        self.assertIn("metin", o)


if __name__ == "__main__":
    unittest.main()
