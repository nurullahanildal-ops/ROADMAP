# ruff: noqa: E501
"""MOT-HRT-29: metro ağacı (ana dal > alt dal > madde > açıklama, yatay kayan satırlar) ve paneller (sürükle, boyutla, gizle)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import harita_sayfa

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
EXT = KOK / "eklenti" / "yh-harita" / "extension.js"
NODE = shutil.which("node")

YOL = [
    {"kod": "A-1", "baslik": "Kök iş", "sade": "Kök iş açıklaması", "durum": "x", "alan": "Harita (2. parça)", "ana": "Motor", "ust": ""},
    {"kod": "A-1a", "baslik": "Alt adım", "durum": "x", "alan": "Harita (2. parça)", "ana": "Motor", "ust": "A-1"},
    {"kod": "A-2", "baslik": "İkinci iş", "durum": " ", "alan": "Harita", "ana": "Motor", "ust": ""},
    {"kod": "B-1", "baslik": "Sorgu işi", "durum": "?", "alan": "Sorgu", "ana": "Motor", "ust": ""},
    {"kod": "Y-1", "baslik": "Yayın işi", "durum": " ", "alan": "Herkese açık sürüm", "ana": "Yayın", "ust": ""},
]
VERI = {"yol": YOL, "pano": {"simdi": {"kod": "A-2"}}, "ayrinti": {"A-1": {"kabul": "birinci; ikinci", "kanit": "test 3/3"}}}


def js(fonk: str, *arg: object) -> str:
    kod = f"const k=require(process.argv[1]);const a=JSON.parse(process.argv[2]);process.stdout.write(String(k.{fonk}(...a)))"
    r = subprocess.run([NODE or "node", "-e", kod, str(JS), json.dumps(list(arg))], capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@unittest.skipUnless(NODE, "node yok")
class MetroAgacTesti(unittest.TestCase):
    def test_varsayilan_buradasin_dali_acik(self) -> None:
        h = js("metroAgacHtml", VERI, {}, None)
        self.assertEqual(h.count('class="msatir"'), 3, "ana dallar + alt dallar + maddeler")
        self.assertIn('class="mist m-ana secili" data-ana="Motor"', h)
        self.assertIn('class="mist m-alan secili" data-alan="Harita"', h, "parçalar tek alt dal: Harita (2. parça) = Harita")
        self.assertIn('data-kod="A-1"', h)
        self.assertIn("1/1 adım", h)
        self.assertNotIn('data-kod="A-1a"', h, "alt adım istasyon değil, açıklamada")
        self.assertNotIn("maciklama", h)

    def test_ana_dal_secilince_yalniz_alt_dallar(self) -> None:
        h = js("metroAgacHtml", VERI, {}, {"ana": "Yayın", "alan": "", "madde": ""})
        self.assertEqual(h.count('class="msatir"'), 2)
        self.assertIn('data-alan="Herkese açık sürüm"', h)
        self.assertNotIn('data-alan="Sorgu"', h)
        kapali = js("metroAgacHtml", VERI, {}, {"ana": "", "alan": "", "madde": ""})
        self.assertEqual(kapali.count('class="msatir"'), 1, "aynı dala yeniden tıklamak kapatır")

    def test_madde_aciklamasi_ici_ve_disari(self) -> None:
        sec = {"ana": "Motor", "alan": "Harita", "madde": "A-1"}
        h = js("metroAgacHtml", VERI, {}, sec)
        self.assertIn('class="maciklama" data-kod="A-1"', h)
        self.assertIn("Kök iş açıklaması", h)
        self.assertIn("Teknik başlık: Kök iş", h)
        self.assertIn("Ne bekleniyor:", h)
        self.assertIn("test 3/3", h)
        self.assertIn('class="m-alt" data-kod="A-1a"', h)
        self.assertIn('class="mist m-mad secili" data-kod="A-1"', h)
        d = js("metroAgacHtml", VERI, {}, sec, {"disari": True})
        self.assertNotIn("maciklama", d, "Ayrıntı paneli açıksa açıklama orada")

    def test_satirlar_yatay_kayar_ve_suzgec(self) -> None:
        s = (KOK / "harita" / "harita.html").read_text(encoding="utf-8")
        self.assertIn(".mray{overflow-x:auto", s)
        self.assertIn(".mray-ic{position:relative;display:flex;width:max-content", s)
        self.assertIn("Eşleşen madde yok", js("metroAgacHtml", VERI, {"q": "zzz"}, None))
        self.assertIn("Yol verisi yok", js("metroAgacHtml", {}, {}, None))


@unittest.skipUnless(NODE, "node yok")
class PanelTesti(unittest.TestCase):
    def test_her_bolum_gizlenir_ve_surukenir(self) -> None:
        h = js("yerlesimHtml", VERI, {}, None)
        for id_ in ("canli", "beklenen", "durum", "sorunlar", "kosusonu", "ilerleme", "yol", "ayrinti", "kararlar", "gece", "grafik", "isler"):
            with self.subTest(id_):
                self.assertIn(f'data-panel="{id_}" style="width:calc(', h)
                self.assertIn(f'class="pgizle" data-panel="{id_}"', h)
                self.assertIn(f'class="panelgoster" data-panel="{id_}" checked', h)
        self.assertEqual(h.count('<h3 class="ph" draggable="true"'), 12)
        self.assertEqual(h.count('class="paciklama"'), 12,"her panelin başlık altı açıklaması var")
        self.assertIn("Düzeni sıfırla", h)

    def test_genislik_satiri_doldurur(self) -> None:
        self.assertEqual(js("panelGenislik", 25), "calc(25% - 12px + 3.00px)")
        self.assertEqual(js("panelGenislik", 100), "calc(100% - 12px + 12.00px)")

    def test_eklenti_duzeni_calisma_alaninda_saklar(self) -> None:
        betik = r"""
const ext = require(process.argv[2]); const kok = process.argv[3];
const saklanan = {}; let mesaj = null; const giden = [];
const vscode = {
  workspace: { workspaceFolders: [{ uri: { fsPath: kok } }], createFileSystemWatcher: () => ({ onDidChange() {}, onDidCreate() {}, onDidDelete() {}, dispose() {} }), getConfiguration: () => ({ get: () => [] }) },
  RelativePattern: function () {}, ViewColumn: { Beside: 2 },
  window: { createWebviewPanel: () => ({ webview: { html: "", cspSource: "", postMessage: (m) => giden.push(m), onDidReceiveMessage: (f) => { mesaj = f; } }, onDidDispose() {}, reveal() {} }), showWarningMessage() {} },
  commands: { registerCommand: (ad, f) => { if (ad === "yh.haritayiAc") f(); return { dispose() {} }; } },
};
ext.activate({ subscriptions: [], workspaceState: { get: (k) => saklanan[k], update: (k, v) => { saklanan[k] = v; } } }, vscode);
mesaj({ duzen: { sira: ["yol", "canli"], gizli: { gece: true }, boyut: {} } });
mesaj({ duzen: "bozuk" });
console.log(JSON.stringify({ saklanan, sonDuzen: giden.filter((m) => m.veri).map((m) => m.duzen).pop() }));
"""
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "yol-haritasi" / "_durum").mkdir(parents=True)
            (Path(t) / "yol-haritasi" / "_durum" / "harita.json").write_text("{}", encoding="utf-8")
            b = Path(t) / "b.js"
            b.write_text(betik, encoding="utf-8")
            r = subprocess.run([NODE or "node", str(b), str(EXT), t], capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(o["saklanan"]["yh.duzen"], {"sira": ["yol", "canli"], "gizli": {"gece": True}, "boyut": {}}, "bozuk düzen yazılmaz")


VERI_DOSYA = KOK / "yol-haritasi" / "_durum" / "harita.json"


@unittest.skipIf(sync_playwright is None, "playwright yok")
class TarayiciTesti(unittest.TestCase):
    """Gerçek sayfada: dala tıkla > alt dallar, alt dala > maddeler, maddeye > açıklama; gizle / aç, sürükle, boyutla, yeniden yükle."""

    def test_tiklama_surukleme_boyut(self) -> None:
        v = {"yol": YOL, "pano": {"simdi": {"kod": "A-2"}}, "ayrinti": VERI["ayrinti"]}
        with tempfile.TemporaryDirectory() as d:
            sayfa = Path(d) / "h.html"
            sayfa.write_text(harita_sayfa.html(v), encoding="utf-8")
            with sync_playwright() as p:
                try:
                    b = p.chromium.launch()
                except Exception as e:  # tarayıcı kurulu değil
                    self.skipTest(f"chromium açılamadı: {str(e)[:80]}")
                try:
                    s = b.new_page(viewport={"width": 1600, "height": 1000})
                    hata: list[str] = []
                    s.on("pageerror", lambda e: hata.append(str(e)))
                    s.goto(sayfa.as_uri())
                    s.wait_for_selector(".pano")
                    s.click('.m-ana[data-ana="Yayın"]')
                    self.assertEqual(s.locator(".msatir").count(), 2)
                    s.click('.m-alan[data-alan="Herkese açık sürüm"]')
                    self.assertEqual(s.locator(".m-mad").count(), 1)
                    s.click('.m-ana[data-ana="Motor"]')
                    s.click('.m-alan[data-alan="Harita"]')
                    s.click('.m-mad[data-kod="A-1"]')
                    self.assertEqual(s.get_attribute("#ayrinti .maciklama", "data-kod"), "A-1", "açıklama Ayrıntı panelinde")
                    s.click("#ayrinti .m-alt")
                    self.assertEqual(s.get_attribute("#ayrinti .maciklama", "data-kod"), "A-1a")
                    s.click("#ayrinti .m-kapat")
                    self.assertEqual(s.locator("#ayrinti .maciklama").count(), 0)
                    satir = ("() => {const p=document.getElementById('pano'), r=document.querySelector('.p-sorunlar').getBoundingClientRect();"
                             "const a=[...p.children].filter(x=>!x.hidden&&x.offsetParent&&Math.abs(x.getBoundingClientRect().top-r.top)<2);"
                             "return Math.round(Math.max(...a.map(x=>x.getBoundingClientRect().right))-Math.min(...a.map(x=>x.getBoundingClientRect().left))-p.clientWidth)}")
                    s.click('.pgizle[data-panel="durum"]')
                    self.assertTrue(s.evaluate("document.querySelector('.panel[data-panel=durum]').hidden"))
                    s.wait_for_timeout(400)
                    self.assertLessEqual(abs(s.evaluate(satir)), 2, "gizlenen panelin yeri satırdakilere dağılır, satır tam dolar")
                    s.click(".panelmenu-ac")
                    s.check('.panelgoster[data-panel="durum"]')
                    self.assertFalse(s.evaluate("document.querySelector('.panel[data-panel=durum]').hidden"))
                    s.click(".panelmenu-ac")
                    s.drag_and_drop(".p-sorunlar h3.ph", ".p-durum", target_position={"x": 10, "y": 40})  # beklenen boş: uyur
                    sira = "[...document.getElementById('pano').children].map(x=>x.dataset.panel).slice(0,3).join(',')"
                    self.assertEqual(s.evaluate(sira), "canli,beklenen,sorunlar")
                    s.evaluate("() => {const x=document.querySelector('.p-durum');x.style.width='500px';x.style.height='350px';document.dispatchEvent(new MouseEvent('mouseup'))}")
                    s.wait_for_timeout(50)
                    s.reload()
                    s.wait_for_selector(".pano")
                    self.assertEqual(s.evaluate(sira), "canli,beklenen,sorunlar", "düzen yeniden yüklemede kalır")
                    self.assertEqual(s.evaluate("document.querySelector('.p-durum').style.height"), "350px")
                    self.assertEqual(s.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"), 0)
                    self.assertEqual(hata, [])
                finally:
                    b.close()


if __name__ == "__main__":
    unittest.main()
