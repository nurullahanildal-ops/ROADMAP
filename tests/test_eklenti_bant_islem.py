# ruff: noqa: E501
"""Canlı bant düğmeleri sonucu panelde (Durdur, Duraklat, Devam, Başlat, Yenile, Vekil), Vekili aç düğmesi ve
yh eski olunca push edilmişse otomatik güncelleme + panel / kenar yenilemesi."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
JS = KOK / "harita" / "kokpit.js"
HTML = KOK / "harita" / "harita.html"
NODE = shutil.which("node")


def node(kod: str, *arg: str, env: dict | None = None) -> str:
    import os
    r = subprocess.run([NODE or "node", "-e", kod, *arg], capture_output=True, encoding="utf-8", timeout=60,
                       env={**os.environ, **(env or {})})
    assert r.returncode == 0, r.stderr
    return r.stdout


# Sahte VS Code: panel açılır, iletiler kaydedilir; `yh` çağrıları senaryodan yanıtlanır (s.yanit[komut] = [hata, out, errout]).
PANEL = r"""
const ext=require(process.argv[1]);const s=JSON.parse(process.argv[2]);let tut=null;const cagri=[],post=[],uyari=[];let html=0;
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:s.kok}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(m){uyari.push(m)},showInformationMessage(){},createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){html++},postMessage(x){post.push(x)},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{const ad=a[5];cagri.push(a.slice(5));
  const y=(s.yanit||{})[ad]||[null,"tamam",""];setTimeout(()=>cb(y[0]?new Error(y[0]):null,y[1],y[2]),0);});
global.ac();post.length=0;tut(s.ileti);
setTimeout(()=>process.stdout.write(JSON.stringify({cagri,post,uyari})),100);
"""


def panel(ileti: dict, yanit: dict | None = None) -> dict:
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "yol-haritasi" / "_durum").mkdir(parents=True)
        return json.loads(node(PANEL, str(EXT), json.dumps({"kok": t, "ileti": ileti, "yanit": yanit or {}})))


def sonuc(o: dict) -> list:
    return [p["bantsonuc"] for p in o["post"] if "bantsonuc" in p]


@unittest.skipUnless(NODE, "node yok")
class BantSonucTest(unittest.TestCase):
    def test_durdur_hatasi_panelde_yazilir(self) -> None:
        o = panel({"dur": True}, {"kos": ["x", "", "Traceback ...\nyolharitasi.hata.YhHata: sürücü yok"]})
        self.assertEqual(sonuc(o), [{"ad": "dur", "ok": False, "metin": "Durdurulamadı: yolharitasi.hata.YhHata: sürücü yok"}])
        self.assertTrue(any("sürücü yok" in m for m in o["uyari"]))

    def test_durdur_basarisi_panelde_yazilir(self) -> None:
        o = panel({"dur": True}, {"kos": [None, "durdurma isteği yazıldı\n", ""]})
        self.assertEqual(sonuc(o), [{"ad": "dur", "ok": True, "metin": "durdurma isteği yazıldı"}])

    def test_duraklat_devam_sonucu(self) -> None:
        o = panel({"duraklat": {"kod": "A-1"}}, {"duraklat": ["x", "", "A-1 çalışmıyor"]})
        self.assertEqual(sonuc(o), [{"ad": "duraklat", "ok": False, "metin": "Duraklatılamadı: A-1 çalışmıyor"}])
        o = panel({"devam": {"kod": "A-1"}})
        self.assertEqual(sonuc(o), [{"ad": "devam", "ok": True, "metin": "tamam"}])
        o = panel({"duraklat": {"kod": "kötü kod"}})
        self.assertEqual(o["cagri"], [])
        self.assertEqual(sonuc(o)[0]["ok"], False)

    def test_kos_baslat_hatasi(self) -> None:
        o = panel({"kosbaslat": True}, {"kos": ["x", "", "ZATEN SÜRÜYOR"]})
        self.assertEqual(sonuc(o), [{"ad": "kosbaslat", "ok": False, "metin": "Koşu başlatılamadı: ZATEN SÜRÜYOR"}])

    def test_kos_baslat_zaten_acik(self) -> None:
        """Bilgisayar uyuyup uyandı: kayıt bir saatten eski, sürücü yaşıyor. Başlat nedeni düz yazar, bant canlıya döner."""
        kod = ("const e=require(process.argv[1]),k=process.argv[2],d=()=>e.canliDurum(k,1e6,()=>true).canli;const o=d();"
               "process.stdout.write(JSON.stringify([o,e.baslatMetni(k,'ZATEN SÜRÜYOR pid 77 · günlük x'),d(),e.baslatMetni(k,'DEVREDİLDİ pid 78 · x')]))")
        for bekliyor, metin in (("kişi: 3 soru bekliyor · 3 madde atlandı", "Koşu zaten açık; 3 soruya cevap bekliyor"),
                                ("iş yok", "Koşu zaten açık; hazır iş yok, yeni iş gelince kendisi alır")):
            with tempfile.TemporaryDirectory() as t:
                dur = Path(t) / "yol-haritasi" / "_durum"
                dur.mkdir(parents=True)
                (dur / "kos_canli.json").write_text(json.dumps({"surucu": {"pid": 77}, "guncelleme": 1e6 - 4000, "bekliyor": bekliyor,
                                                                "asama": {"ad": "bosta", "metin": "bekliyor", "baslangic": 1}}), encoding="utf-8")
                self.assertEqual(json.loads(node(kod, str(EXT), t)), [False, metin, True, "Koşu başladı"])

    def test_vekil_ac(self) -> None:
        o = panel({"vekil": True}, {"vekil": [None, "vekil açıldı (C:/x/kisi.toml); kritik olmayan soruları yh cevaplar\n", ""]})
        self.assertIn(["vekil", "ac"], o["cagri"])
        self.assertEqual(sonuc(o)[0]["ad"], "vekil")
        self.assertTrue(sonuc(o)[0]["ok"])

    def test_yenile_beklemeden_ciz_sonra_sonuc(self) -> None:
        o = panel({"yenile": True}, {"uret": ["x", "", "harita.json yazılamadı"]})
        self.assertIn("veri", o["post"][0])  # diskteki hâl `yh uret`i beklemeden gider
        self.assertTrue(o["post"][0]["islemDestek"])
        self.assertEqual(sonuc(o), [{"ad": "yenile", "ok": False, "metin": "Harita yenilenemedi: harita.json yazılamadı"}])


@unittest.skipUnless(NODE, "node yok")
class YardimciTest(unittest.TestCase):
    def ext(self, ifade: str, env: dict | None = None) -> object:
        return json.loads(node("const e=require(process.argv[1]);process.stdout.write(JSON.stringify(" + ifade + "))", str(EXT), env=env))

    def test_komut_hatasi_son_anlamli_satir(self) -> None:
        self.assertEqual(self.ext('e.komutHatasi(new Error("m"),"","a\\nb: neden\\n\\n")'), "b: neden")
        self.assertEqual(self.ext('e.komutHatasi(new Error("m"),"çıktı satırı","")'), "çıktı satırı")
        self.assertEqual(self.ext('e.komutHatasi(new Error("m"),"","")'), "m")

    def test_vekil_komutu_ve_durum(self) -> None:
        self.assertEqual(self.ext('e.vekilKomutu("K")'), ["-3.12", "-m", "yolharitasi", "--kok", "K", "vekil", "ac"])
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(self.ext("e.kisiVekil()", {"YH_EV": t}), False)  # dosya yok: kapalı
            (Path(t) / "kisi.toml").write_text("\ufeff[baska]\nacik = true\n[vekil]\nacik = true  # açık\n", encoding="utf-8")
            self.assertEqual(self.ext("e.kisiVekil()", {"YH_EV": t}), True)
            (Path(t) / "kisi.toml").write_text("[vekil]\nacik = false\n", encoding="utf-8")
            self.assertEqual(self.ext("e.kisiVekil()", {"YH_EV": t}), False)
            (Path(t) / "kisi.toml").write_text("[baska]\nacik = true\n", encoding="utf-8")
            self.assertEqual(self.ext("e.kisiVekil()", {"YH_EV": t}), False)

    def test_surum_ozeti_push_sayisi(self) -> None:
        ham = json.dumps({"eski": True, "katmanlar": {"depo": {"durum": "guncel", "ayrinti": "origin/main: önde 2 · geride 0 (son fetch'e göre)"},
                                                      "vsix": {"durum": "eski", "ayrinti": "panel dosyaları depodan farklı"}}})
        o = self.ext("e.surumOzet(" + json.dumps(ham) + ")")
        self.assertEqual(o["onde"], 2)
        self.assertEqual(o["katmanlar"], [{"ad": "VS Code paneli", "anahtar": "vsix", "ayrinti": "panel dosyaları depodan farklı"}])
        self.assertIsNone(self.ext('e.surumOzet(JSON.stringify({eski:false,katmanlar:{}})).onde'))

    def test_otomatik_guncelleme_karari(self) -> None:
        vsix = {"eski": True, "onde": 0, "katmanlar": [{"anahtar": "vsix"}]}
        depo = {"eski": True, "onde": 0, "katmanlar": [{"anahtar": "depo"}]}
        k = lambda s, kos: self.ext("e.otoGuncelleKarar(" + json.dumps(s) + "," + json.dumps(kos) + ")")  # noqa: E731
        self.assertTrue(k(vsix, False)["yap"])
        self.assertTrue(k(vsix, True)["yap"])  # yalnız panel eski: koşu sürse de yeniden kurulur
        self.assertFalse(k(depo, True)["yap"])  # koşu sürerken depo çekilmez
        self.assertTrue(k(depo, False)["yap"])
        self.assertIn("push edilmemiş 3", k({**depo, "onde": 3}, False)["neden"])
        self.assertFalse(k({**depo, "onde": None}, False)["yap"])
        self.assertTrue(k({**vsix, "onde": 3}, False)["yap"])  # yerel katman: push beklenmez
        self.assertFalse(k({"eski": False, "onde": 0, "katmanlar": []}, False)["yap"])


# Otomatik güncelleme: yalnız kurulu eklentide (Production); `yh guncelle` biterse panel yeni sayfayla yeniden kurulur.
OTO = r"""
const ext=require(process.argv[1]);const s=JSON.parse(process.argv[2]);const cagri=[];let html=0;const kom={};
const sb={show(){},hide(){}};
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:s.kok}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}}),getConfiguration:()=>({get:(a)=>a==="otomatikGuncelle"?s.ayar:undefined})},
RelativePattern:function(){},StatusBarAlignment:{Left:1},ViewColumn:{Beside:2},Uri:{file:(x)=>x},ExtensionMode:{Production:1,Development:2,Test:3},
window:{createStatusBarItem:()=>sb,showWarningMessage(){},showInformationMessage(){},setStatusBarMessage(){},
  createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){html++},postMessage(){},onDidReceiveMessage(){}}})},
commands:{registerCommand:(a,f)=>{kom[a]=f;return{dispose(){}}},executeCommand(){}}};
const ortam=[];const calistir=(k,a,cb,p,sec)=>{const i=a.indexOf("yolharitasi")+1;const ad=a[i]==="--kok"?a[i+2]:a[i];cagri.push(ad);
  if(ad==="surum")cb(null,cagri.filter(c=>c==="surum").length>1?s.sonra:s.surum,"");else if(ad==="guncelle"){ortam.push((sec||{}).env||{});cb(null,"depo: tamam","");}else cb(null,"","");};
const abone=[];ext.activate({subscriptions:abone,extensionMode:s.kip,workspaceState:{get(){},update(){}}},vscode,calistir);
kom["yh.haritayiAc"]();const ilk=html;
setTimeout(()=>{process.stdout.write(JSON.stringify({cagri,ortam,yeniden:html-ilk}));abone.forEach(x=>x.dispose&&x.dispose())},1900);
"""


def surum(onde: int, eski: bool = True, depo: str = "guncel") -> str:
    return json.dumps({"eski": eski, "katmanlar": {
        "depo": {"durum": depo, "ayrinti": f"origin/main: önde {onde} · geride 0 (son fetch'e göre)"},
        "vsix": {"durum": "eski" if eski else "guncel", "ayrinti": "panel dosyaları depodan farklı"}}})


@unittest.skipUnless(NODE, "node yok")
class OtomatikGuncelleTest(unittest.TestCase):
    def kos(self, **s: object) -> dict:
        s.setdefault("kip", 1)
        s.setdefault("sonra", surum(0, eski=False))
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "yol-haritasi" / "_durum").mkdir(parents=True)
            return json.loads(node(OTO, str(EXT), json.dumps({"kok": t, **s})))

    def test_push_edilmisse_kendisi_gunceller_ve_paneli_yeniler(self) -> None:
        o = self.kos(surum=surum(0))
        self.assertEqual(o["cagri"].count("guncelle"), 1)
        self.assertGreaterEqual(o["yeniden"], 1)  # harita paneli yeni harita.html / kokpit.js ile yeniden kuruldu
        self.assertEqual(o["ortam"], [{"YH_GUNCELLE_OTO": "1"}])  # kişi basmadı: `yh guncelle` commit atmaz

    def test_push_edilmemisse_beklenir(self) -> None:
        o = self.kos(surum=surum(2, depo="eski"))  # depo çekilecek ama push edilmemiş commit var
        self.assertNotIn("guncelle", o["cagri"])
        self.assertEqual(o["yeniden"], 0)

    def test_ayar_kapali_ya_da_gelistirme_kipinde_calismaz(self) -> None:
        self.assertNotIn("guncelle", self.kos(surum=surum(0), ayar=False)["cagri"])
        self.assertNotIn("guncelle", self.kos(surum=surum(0), kip=2)["cagri"])

    def test_basarisiz_durum_ikinci_kez_denenmez(self) -> None:
        o = self.kos(surum=surum(0), sonra=surum(0))  # güncelleme sonrası hâlâ aynı eski durum
        self.assertEqual(o["cagri"].count("guncelle"), 1)


@unittest.skipUnless(NODE, "node yok")
class BantHtmlTest(unittest.TestCase):
    def bant(self, c: dict) -> str:
        return node("const k=require(process.argv[1]);process.stdout.write(k.canliBantHtml(JSON.parse(process.argv[2]),{},100))", str(JS), json.dumps(c))

    def test_vekil_dugmesi(self) -> None:
        taban = {"canli": False, "kod": "", "adimlar": []}
        self.assertIn('class="vekilac"', self.bant({**taban, "vekil": False}))
        self.assertIn("vekil açık", self.bant({**taban, "vekil": True}))
        self.assertNotIn("vekil", self.bant(taban))
        calisan = {"canli": True, "surucu": True, "kod": "A-1", "adimlar": [], "vekil": False}
        self.assertIn('class="vekilac"', self.bant(calisan))

    def test_sayfa_sonuc_ve_zaman_asimi(self) -> None:
        h = HTML.read_text(encoding="utf-8")
        self.assertIn("if (d.bantsonuc) { islemBitti(d.bantsonuc); return; }", h)
        self.assertIn('islemBasla("vekil", { vekil: true }, t)', h)
        self.assertIn("Yanıt gelmedi (", h)
        self.assertIn('"Yalnız VS Code panelinde çalışır"', h)


if __name__ == "__main__":
    unittest.main()
