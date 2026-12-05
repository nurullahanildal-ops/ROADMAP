"""MOT-HRT-47a: koşu sürerken soru kartındaki cevap tek basışta gitmiyor; hata sahte belge ile node'da yeniden üretilir.

İleti dizisi: kart çizilir, cevaba basılır, aynı soruyu içeren yeni veri gelir, `cevapsonuc` gelir, bayat veri bir daha gelir.
Düzeltme MOT-HRT-47b: yoldaki / giden cevap yeniden çizimde korunur, işaretçi basılıyken çizim ertelenir.
"""
# ruff: noqa: E501  (gömülü JS satırları uzun)
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any, ClassVar

KOK = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
HTML = KOK / "harita" / "harita.html"

# Sahte belge: #kok innerHTML'i her yazıldığında soru kartları veriden sıfırdan kurulur (gerçek sayfadaki gibi).
SAYFA = r"""
const fs = require("fs"), vm = require("vm");
const src = fs.readFileSync(process.argv[2], "utf8");
const betikler = [...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
function sinif(...ilk) {
  const k = new Set(ilk);
  return { add: (a) => k.add(a), remove: (a) => k.delete(a), contains: (a) => k.has(a),
    toggle: (a, f) => { const ac = f === undefined ? !k.has(a) : !!f; ac ? k.add(a) : k.delete(a); return ac; } };
}
function oge(o) {
  return Object.assign({ innerHTML: "", textContent: "", className: "", classList: sinif(), value: "", children: [], attr: {},
    getAttribute(a) { return this.attr[a] === undefined ? null : this.attr[a]; }, setAttribute(a, v) { this.attr[a] = String(v); },
    hasAttribute(a) { return a in this.attr; }, closest: () => null, querySelector: () => null, querySelectorAll: () => [] }, o);
}
let kartlar = [];
const kap = { querySelectorAll: () => kartlar };
function kartKur(kod, i) {
  const kart = oge({ attr: { "data-kod": kod, "data-i": String(i) }, hidden: i > 0, parentNode: kap, classList: sinif("soruKart"),
    remove() { kartlar = kartlar.filter((k) => k !== this); } });
  const dugme = oge({ tagName: "BUTTON", disabled: false, classList: sinif("cevap", "secenek"), attr: { "data-tur": "soru", "data-kod": kod, "data-yanit": "7 gün" } });
  dugme.closest = (s) => (s.startsWith("button, a") || s === "button.cevap" ? dugme : s === ".soruKart" ? kart : null);
  const durum = oge({ attr: { "data-kod": kod } }), serbest = oge({ attr: { "data-kod": kod } });
  Object.assign(kart, { dugme, durum, serbest,
    querySelector: (s) => (s === ".cevapdurum" ? durum : s === ".serbest" ? serbest : null),
    querySelectorAll: (s) => (s === "button.cevap" ? [dugme] : []) });
  return kart;
}
const sayac = { kok: 0 };
let kokHtml = "";
const kok = oge({ contains: () => false });
Object.defineProperty(kok, "innerHTML", { get: () => kokHtml, set(v) { kokHtml = v; sayac.kok++; kartlar = JSON.parse(v).map(kartKur); } });
const govde = oge({});
const dinleyici = { doc: {}, win: {} };
const sabit = { veri: oge({ textContent: JSON.stringify({ n: 0, sorular: [] }) }), sonbak: oge({}), suzgec: oge({}), cekmece: oge({}), kok };
const doc = { body: govde, activeElement: govde, getElementById: (i) => sabit[i] || null, querySelector: () => null,
  querySelectorAll(s) {
    if (s === ".sorular .soruKart") return kartlar;
    if (s === "input.serbest") return kartlar.map((k) => k.serbest);
    if (s === ".cevapdurum") return kartlar.map((k) => k.durum);
    const m = /^button\.cevap\[data-kod="([^"]*)"\]$/.exec(s);
    return m ? kartlar.filter((k) => k.getAttribute("data-kod") === m[1]).map((k) => k.dugme) : [];
  },
  addEventListener: (t, f) => { (dinleyici.doc[t] = dinleyici.doc[t] || []).push(f); } };
const post = [];
const ctx = {
  document: doc, setTimeout: (f) => { f(); return 1; }, clearTimeout() {}, console,
  acquireVsCodeApi: () => ({ getState: () => ({}), setState() {}, postMessage: (m) => post.push(m) }),
  matchMedia: () => ({ matches: false }), fetch: () => new Promise(() => {}),
  suzgecHtml: () => "", yerlesimHtml: (v) => JSON.stringify(v.sorular), sonBakisHtml: () => "",
  gezintiYeni: () => ({ yigin: [], i: -1 }),
};
ctx.window = Object.assign(ctx, { scrollY: 0, scrollTo() {}, addEventListener: (t, f) => { (dinleyici.win[t] = dinleyici.win[t] || []).push(f); } });
vm.createContext(ctx);
vm.runInContext(betikler[betikler.length - 1], ctx);
const ileti = (d) => dinleyici.win.message.forEach((f) => f({ data: d }));
const olay = (tur, t) => (dinleyici.doc[tur] || []).forEach((f) => f({ target: t, preventDefault() {}, clientX: 0, clientY: 0 }));
const veri = (n) => ({ n, sorular: ["A-1"] });
const kartAl = (kod) => kartlar.find((k) => k.getAttribute("data-kod") === kod);
const durumAl = () => { const k = kartAl("A-1"); return !k ? { var: false } : { var: true, gizli: !!k.hidden, kapali: !!k.dugme.disabled, gidiyor: k.dugme.classList.contains("gidiyor"), yazi: k.durum.textContent }; };
const sonuc = {};

ileti({ veri: veri(1) });
sonuc.ilk = durumAl();
olay("click", kartAl("A-1").dugme);
sonuc.tik = durumAl();
ileti({ veri: veri(2) }); // koşu harita.json'u yeniden yazdı: soru henüz listede
sonuc.arada = durumAl();
const kalan = kartAl("A-1");
if (!kalan.dugme.disabled) olay("click", kalan.dugme); // düğme yeniden etkin görünürse kişi bir daha basar
sonuc.gonderim = post.filter((m) => m.cevap).map((m) => m.cevap.kod);
ileti({ cevapsonuc: { kod: "A-1", ok: true } });
sonuc.sonuc = durumAl();
ileti({ veri: veri(3) }); // eklenti uret'ten önce eldeki (bayat) harita.json'u yollar
sonuc.bayat = durumAl();
ileti({ veri: { n: 4, sorular: [] } });
sonuc.onay = durumAl();

// İşaretçi basılıyken gelen veri: basılan düğme yerinden oynarsa tık olayı hiç oluşmaz
ileti({ veri: { n: 5, sorular: ["C-3"] } });
const c0 = sayac.kok, basilan = kartAl("C-3").dugme;
olay("pointerdown", basilan);
ileti({ veri: { n: 6, sorular: ["D-4", "C-3"] } });
sonuc.basiliCizim = sayac.kok - c0;
olay("pointerup", basilan); // bırakınca ertelenen veri çizilir
sonuc.birakinca = sayac.kok - c0;
// Hata sonucu: yeniden çizimde yazı kalır, düğme etkin
olay("click", kartAl("C-3").dugme);
ileti({ cevapsonuc: { kod: "C-3", ok: false, hata: "x" } });
ileti({ veri: { n: 7, sorular: ["C-3"] } });
const h = kartAl("C-3");
sonuc.hata = { kapali: !!h.dugme.disabled, yazi: h.durum.textContent };
console.log(JSON.stringify(sonuc));
"""


@unittest.skipUnless(NODE, "node yok")
class CevapTekBasisTesti(unittest.TestCase):
    s: ClassVar[dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        with tempfile.TemporaryDirectory() as d:
            betik = Path(d) / "sayfa.js"
            betik.write_text(SAYFA, encoding="utf-8")
            r = subprocess.run([NODE or "node", str(betik), str(HTML)], capture_output=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr
        cls.s = json.loads(r.stdout)

    def test_duzenek_kart_cizilir_ve_tik_cevabi_yollar(self) -> None:
        self.assertEqual(self.s["ilk"], {"var": True, "gizli": False, "kapali": False, "gidiyor": False, "yazi": ""})
        self.assertEqual(self.s["tik"], {"var": True, "gizli": False, "kapali": True, "gidiyor": True, "yazi": "gönderiliyor…"})
        self.assertEqual(self.s["gonderim"][0], "A-1")
        self.assertEqual(self.s["sonuc"], {"var": False}, "başarılı sonuç kartı düşürür")
        self.assertEqual(self.s["onay"], {"var": False})

    def test_yeniden_cizim_gonderiliyor_durumunu_korur(self) -> None:
        a = self.s["arada"]
        if a["var"] and not a["gizli"]:  # kart gizlenmediyse düğme "gidiyor" kalmalı
            self.assertEqual((a["kapali"], a["gidiyor"], a["yazi"]), (True, True, "gönderiliyor…"))

    def test_cevap_motora_bir_kez_gider(self) -> None:
        self.assertEqual(self.s["gonderim"], ["A-1"])

    def test_bayat_veri_cevaplanan_karti_geri_getirmez(self) -> None:
        b = self.s["bayat"]
        self.assertTrue(not b["var"] or b["gizli"], b)

    def test_isaretci_basiliyken_cizim_ertelenir(self) -> None:
        self.assertEqual(self.s["basiliCizim"], 0)
        self.assertEqual(self.s["birakinca"], 1)

    def test_hata_yazisi_yeniden_cizimde_kalir(self) -> None:
        self.assertEqual(self.s["hata"], {"kapali": False, "yazi": "hata: x"})


if __name__ == "__main__":
    unittest.main()
