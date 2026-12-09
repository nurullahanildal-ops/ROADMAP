# ruff: noqa: E501, UP031
"""Canlı operasyon paneli görünümü ve eklenti bağı: iki makine kartı, birden çok ajan, test durumu, eski / bilinmeyen
veri, kontrol düğmeleri (yalnız uyan durumda), tek uçuş, onay, uyarlanabilir yenileme."""

from __future__ import annotations

import json
import unittest
from typing import Any

from tests.test_eklenti_bant_islem import EXT, JS, NODE, node

OPJS = EXT.parent / "src" / "operasyon" / "index.js"
SIMDI = 1_800_000_000


def ajan(kod: str, **ek: Any) -> dict[str, Any]:
    return {"yuva": 1, "kod": kod, "baslik": "İş " + kod, "model": "sonnet", "efor": "medium", "baslangic": SIMDI - 600,
            "adim": 5, "arac": "Read", "ayrinti": "a.py", "arac_zaman": SIMDI - 5, "arac_bitti": SIMDI - 4,
            "durum": "calisiyor", "dal": "yh/is/" + kod, "agac": ".yh-is/" + kod.lower(), "sha": "abc1234", "taban": "0001111",
            "test": {"calisiyor": False}, "adimlar": [], **ek}


def makine(ad: str, bu: bool = False, **ek: Any) -> dict[str, Any]:
    return {"makine": ad, "bu": bu, "acik": True, "ayrinti": True, "durum": "calisiyor", "zaman": "2027-01-15T08:00:00+03:00",
            "saat": SIMDI - 30, "yas_sn": 30, "surucu": {"var": True, "kip": "gece", "pid": 7}, "dur_istegi": False,
            "duraklatilan": [], "ajanlar": [], "tam_test": {"calisiyor": False}, "testler": None,
            "vekil": {"acik": True, "etkin": True, "neden": "", "son": None}, "olcum": None, "olaylar": [], **ek}


def model(*mk: dict[str, Any], **genel: Any) -> dict[str, Any]:
    g = {"durum": "calisiyor", "cevrimici": sum(1 for m in mk if m["acik"]), "makine": len(mk), "eski": [], "ayrintisiz": [],
         "ajan": 0, "is": 0, "test": 0, "sirada": 3, "biten": 2, "basarisiz": 0, **genel}
    return {"surum": 1, "saat": SIMDI, "uretildi": "", "makineler": list(mk), "genel": g,
            "kuyruk": {"calisan": [], "test": [], "sirada": [], "sirada_toplam": 0}, "olaylar": []}


@unittest.skipUnless(NODE, "node yok")
class GorunumTesti(unittest.TestCase):
    def ciz(self, m: Any, ifade: str = "k.operasyonHtml(m,null,%d,{},null)" % SIMDI) -> str:
        betik = f"const k=require({json.dumps(JS.as_posix())});const m={json.dumps(m)};process.stdout.write({ifade})"
        return node(betik)

    def test_iki_makine_ayri_ve_coklu_ajan(self) -> None:
        h = self.ciz(model(makine("ana", True, ajanlar=[ajan("MOT-A-1"), ajan("MOT-A-2"), ajan("MOT-A-3")]),
                           makine("laptop", ajanlar=[ajan("MOT-B-1")])))
        self.assertIn('data-makine="ana"', h)
        self.assertIn('data-makine="laptop"', h)
        for kod in ("MOT-A-1", "MOT-A-2", "MOT-A-3", "MOT-B-1"):
            self.assertIn(f'data-kod="{kod}"', h)
        self.assertIn("yh/is/MOT-A-2", h)
        self.assertIn(".yh-is/mot-b-1", h)
        self.assertIn("Sistem çalışıyor", h)

    def test_test_calisiyor_ve_calismiyor_ayri(self) -> None:
        t = {"calisiyor": True, "tur": "test", "ad": "test_kos", "komut": "py -m unittest tests.test_kos", "baslangic": SIMDI - 75}
        h = self.ciz(model(makine("ana", True, ajanlar=[ajan("MOT-A-1", test=t), ajan("MOT-A-2")])))
        self.assertIn("Test çalışıyor: <b>test_kos</b>", h)
        self.assertIn("1 dk 15 sn", h)
        self.assertIn("○ Test çalışmıyor", h)
        self.assertIn("Son araç (bitti): <b>Read</b>", h, "bitmiş araç 'Şu an' diye gösterilmez")

    def test_cevrimdisi_es_son_bilinen_aktif_degil(self) -> None:
        lap = makine("laptop", acik=False, durum="cevrimdisi", son_bilinen_durum="calisiyor", yas_sn=4000, saat=SIMDI - 4000,
                     ajanlar=[ajan("MOT-B-1")])
        h = self.ciz(model(makine("ana", True), lap, eski=["laptop"]))
        kart = h[h.index('data-makine="laptop"'):]
        self.assertIn("Çevrimdışı", kart)
        self.assertIn("Son bilinen", kart)
        self.assertIn("Veri eski", kart)
        self.assertNotIn("◐</span>Çalışıyor", kart)
        self.assertNotIn('data-eylem="dur" data-kapsam="laptop"', h)

    def test_ayrintisiz_eski_motor(self) -> None:
        lap = makine("laptop", ayrinti=False, ajanlar=[ajan("MOT-B-1", test={"calisiyor": None}, dal="", agac="", sha="")])
        h = self.ciz(model(makine("ana", True), lap, ayrintisiz=["laptop"]))
        self.assertIn("Eşin motoru eski", h)
        self.assertIn("Test durumu bilinmiyor", h)
        self.assertNotIn('data-eylem="duraklat" data-kapsam="laptop"', h)
        self.assertNotIn('data-eylem="dur" data-kapsam="laptop"', h)

    def test_durduruluyor_dogrulanmadan_durdu_degil(self) -> None:
        h = self.ciz(model(makine("ana", True, durum="durduruluyor", dur_istegi=True), durum="durduruluyor"))
        self.assertIn("Durduruluyor…", h)
        self.assertNotIn("Durduruldu", h)
        self.assertNotIn('data-eylem="dur" data-kapsam="ana"', h)

    def test_kontrol_dugmeleri_duruma_gore(self) -> None:
        h = self.ciz(model(makine("ana", True, ajanlar=[ajan("MOT-A-1")]), makine("laptop", surucu={"var": False}, durum="durdu")))
        self.assertIn('data-eylem="duraklat" data-kapsam="ana" data-gordugu="calisiyor"', h)
        self.assertIn('data-eylem="dur" data-kapsam="ana"', h)
        self.assertIn('data-eylem="baslat" data-kapsam="laptop" data-gordugu="durdu"', h)
        self.assertNotIn('data-eylem="baslat" data-kapsam="ana"', h)
        self.assertIn('data-eylem="dur" data-kapsam="hepsi"', h)

    def test_sessiz_ajanda_kontrol_et(self) -> None:
        sessiz = ajan("MOT-A-1", durum="sessiz", sessiz_sn=900)
        h = self.ciz(model(makine("ana", True, durum="sorun", ajanlar=[sessiz, ajan("MOT-A-2")]), durum="sorun"))
        self.assertIn('data-eylem="denetle" data-kapsam="ana" data-gordugu="sorun"', h)
        self.assertIn('data-eylem="denetle" data-kapsam="hepsi"', h)
        self.assertIn("15 dk araç / olay yok: durmuş, takılmış ya da uzun iş sürüyor olabilir", h)
        self.assertEqual(h.count('data-eylem="denetle" data-kapsam="ana"'), 2, "ajan kartında ve makine kartında")
        h = self.ciz(model(makine("ana", True, ajanlar=[ajan("MOT-A-1")])))
        self.assertNotIn('data-eylem="denetle"', h, "sorun yokken düğme yok")

    def test_duraklatilan_makine_devam(self) -> None:
        h = self.ciz(model(makine("ana", True, durum="duraklatildi", surucu={"var": False}, duraklatilan=["MOT-A-1"]), durum="duraklatildi"))
        self.assertIn('data-eylem="devam" data-kapsam="ana"', h)
        self.assertIn("Duraklatıldı", h)

    def test_model_yoksa_eski_bant_ve_hata(self) -> None:
        h = self.ciz(None, "k.operasyonHtml(null,null,%d,{},{metin:'süre sınırı'})" % SIMDI)
        self.assertIn("İki bilgisayar verisi alınamadı: süre sınırı", h)
        self.assertIn("canlibant", h)

    def test_eski_model_uyarisi(self) -> None:
        h = self.ciz(model(makine("ana", True)), "k.operasyonHtml(m,null,%d,{},null)" % (SIMDI + 300))
        self.assertIn("veri eski", h)

    def test_kismi_test_tam_gibi_gosterilmez(self) -> None:
        t = {"tam": None, "gecen_sha": "", "dal": {"zaman": "", "dal": "yh/laptop/x", "sonuc": "geçti", "metin": "", "kapsam": "kısmi: etkilenen testler + 23 bekçi"}}
        h = self.ciz(model(makine("ana", True, testler=t)))
        self.assertIn("kısmi: etkilenen testler + 23 bekçi", h)
        self.assertIn("Son tam test kaydı yok", h)
        self.assertIn("Son PASS SHA: <span", h)

    def test_gunluk_suzgeci(self) -> None:
        m = model(makine("ana", True), makine("laptop"))
        m["olaylar"] = [{"zaman": "2027-01-15T08:00:00+03:00", "tur": "test", "metin": "tam test: geçti", "kod": "", "makine": "ana", "ek": ""},
                        {"zaman": "2027-01-15T08:01:00+03:00", "tur": "git", "metin": "commit atıldı", "kod": "", "makine": "laptop", "ek": ""}]
        h = self.ciz(m, "(k.opFiltreYap('mk:laptop'),k.operasyonHtml(m,null,%d,{},null))" % SIMDI)
        self.assertIn("commit atıldı", h)
        self.assertNotIn("tam test: geçti", h)
        h = self.ciz(m, "(k.opFiltreYap('test'),k.operasyonHtml(m,null,%d,{},null))" % SIMDI)
        self.assertIn("tam test: geçti", h)
        self.assertNotIn("commit atıldı", h)

    def test_canli_adimlar_bu_makineye_islenir(self) -> None:
        canli = {"ajanlar": [{"kod": "MOT-A-1", "adim": 9, "arac": "Bash", "aracAyrinti": "git status", "aracZaman": SIMDI - 2, "aracBitti": 0,
                              "adimlar": [{"saat": "08:00:01", "arac": "Bash", "ayrinti": "git status"}]}]}
        h = self.ciz(model(makine("ana", True, ajanlar=[ajan("MOT-A-1")])), "k.operasyonHtml(m,%s,%d,{},null)" % (json.dumps(canli), SIMDI))
        self.assertIn("9 adım", h)
        self.assertIn("git status", h)

    def test_yerlesim_modeli_kullanir(self) -> None:
        h = self.ciz(model(makine("ana", True)), "(k.opModelYap(m,null),k.yerlesimHtml({},{},null))")
        self.assertIn("YH CANLI OPERASYON", h)


@unittest.skipUnless(NODE, "node yok")
class EklentiModulTesti(unittest.TestCase):
    def js(self, ifade: str) -> Any:
        return json.loads(node(f"const o=require({json.dumps(OPJS.as_posix())});process.stdout.write(JSON.stringify({ifade}))"))

    def test_kontrol_komutu_beyaz_liste(self) -> None:
        self.assertEqual(self.js("o.opKontrolKomutu('K',{eylem:'dur',kapsam:'laptop',gordugu:'calisiyor'})")[-7:],
                         ["kontrol", "dur", "--kapsam", "laptop", "--gordugu", "calisiyor", "--json"])
        self.assertIsNone(self.js("o.opKontrolKomutu('K',{eylem:'rm',kapsam:'hepsi'})"))
        self.assertEqual(self.js("o.opKontrolKomutu('K',{eylem:'denetle',kapsam:'bu'})")[-5:], ["kontrol", "denetle", "--kapsam", "bu", "--json"])
        self.assertIsNone(self.js("o.opOnay({eylem:'denetle',kapsam:'hepsi'})"), "Kontrol et onay sormaz")
        self.assertIsNone(self.js("o.opKontrolKomutu('K',{eylem:'dur',kapsam:'x; del'})"))
        self.assertNotIn("--gordugu", self.js("o.opKontrolKomutu('K',{eylem:'dur',kapsam:'hepsi',gordugu:'<x>'})"))

    def test_onay_yalniz_durdur_ve_hepsini_duraklat(self) -> None:
        self.assertIsNotNone(self.js("o.opOnay({eylem:'dur',kapsam:'ana'})"))
        self.assertIn("Bütün", self.js("o.opOnay({eylem:'dur',kapsam:'hepsi'})")["metin"])
        self.assertIsNotNone(self.js("o.opOnay({eylem:'duraklat',kapsam:'hepsi'})"))
        self.assertIsNone(self.js("o.opOnay({eylem:'duraklat',kapsam:'ana'})"))
        self.assertIsNone(self.js("o.opOnay({eylem:'baslat',kapsam:'hepsi'})"))

    def test_yenileyici_tek_ucus_ve_en_az_aralik(self) -> None:
        r = self.js("""(()=>{let t=0,cek=0,bekle=null,z=[];const y=o.opYenileyici((b)=>{cek++;bekle=b},
          {saat:()=>t,zamanla:(f,ms)=>{z.push(ms);return{f}},iptal:()=>{}});
          const a=y.tetikle(true),b=y.tetikle(true);bekle({genel:{durum:'calisiyor'}});const s1=z.slice();
          t=1000;const c=y.tetikle();return{a,b,cek,s1,c,son:z[z.length-1]}})()""")
        self.assertEqual((r["a"], r["b"], r["cek"]), (True, False, 1), "sürerken ikinci çekim açılmaz")
        self.assertEqual(r["s1"], [4000], "sürerken gelen istek en az aralıkla sona eklenir")
        self.assertFalse(r["c"])
        self.assertEqual(r["son"], 3000)


# Sahte VS Code: kontrol iletisi; `yh` çağrısı geri dönmeden ikinci ileti gelir; onay penceresi senaryodan yanıtlanır.
KONTROL = r"""
const ext=require(process.argv[1]);const s=JSON.parse(process.argv[2]);let tut=null;const cagri=[],post=[],modal=[];let geri=[];
const vscode={workspace:{workspaceFolders:[{uri:{fsPath:"K"}}],createFileSystemWatcher:()=>({onDidChange(){},onDidCreate(){},onDidDelete(){},dispose(){}})},
RelativePattern:function(){},ViewColumn:{Beside:2},
window:{showWarningMessage(m,o,d){if(o&&o.modal){modal.push(m);return Promise.resolve(s.onay?d:undefined)}},showInformationMessage(){},
  createWebviewPanel:()=>({reveal(){},onDidDispose(){},webview:{set html(v){},postMessage(x){post.push(x)},onDidReceiveMessage:(f)=>{tut=f;}}})},
commands:{registerCommand:(a,f)=>{if(a==="yh.haritayiAc")global.ac=f;return{dispose(){}}}},Uri:{file:(x)=>x}};
ext.activate({subscriptions:[],workspaceState:{get(){},update(){}}},vscode,(k,a,cb)=>{const i=a.indexOf("operasyon");
  if(i>=0&&a[i+1]==="kontrol"){cagri.push(a.slice(i));geri.push(()=>cb(null,JSON.stringify({ok:true,metin:"tamam",sonuclar:[]}),""));}
  else cb(null,"","");});
global.ac();post.length=0;
tut({opkontrol:s.k});tut({opkontrol:s.k});
setTimeout(()=>{geri.forEach(f=>f());setTimeout(()=>process.stdout.write(JSON.stringify({cagri,post:post.filter(x=>x.opsonuc).map(x=>x.opsonuc),modal})),20)},20);
"""


@unittest.skipUnless(NODE, "node yok")
class EklentiKontrolTesti(unittest.TestCase):
    def kos(self, k: dict[str, str], onay: bool = True) -> Any:
        return json.loads(node(KONTROL, str(EXT), json.dumps({"k": k, "onay": onay})))

    def test_cift_tik_tek_komut(self) -> None:
        r = self.kos({"eylem": "duraklat", "kapsam": "ana", "gordugu": "calisiyor"})
        self.assertEqual(len(r["cagri"]), 1)
        self.assertEqual(r["cagri"][0][:4], ["operasyon", "kontrol", "duraklat", "--kapsam"])
        self.assertTrue(any(p.get("yinelenen") for p in r["post"]))
        self.assertTrue(any(p["ok"] for p in r["post"]))

    def test_durdur_onaysiz_gitmez(self) -> None:
        r = self.kos({"eylem": "dur", "kapsam": "hepsi", "gordugu": "calisiyor"}, onay=False)
        self.assertEqual(r["cagri"], [])
        self.assertEqual(len(r["modal"]), 1)
        self.assertTrue(any(p.get("vazgecildi") for p in r["post"]))

    def test_durdur_onayla_gider(self) -> None:
        r = self.kos({"eylem": "dur", "kapsam": "hepsi", "gordugu": "calisiyor"})
        self.assertEqual(len(r["cagri"]), 1)
        self.assertIn("hepsi", r["cagri"][0])
