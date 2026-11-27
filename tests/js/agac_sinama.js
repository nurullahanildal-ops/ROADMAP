// yh-agac eklentisi için node sınaması: sahte obsidian + sahte DOM. Bağımlılık yok (node:test).
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const Module = require("node:module");
const path = require("node:path");

// ---------- sahte DOM ----------
class Sinif {
  constructor() { this.s = new Set(); }
  add(c) { this.s.add(c); }
  remove(c) { this.s.delete(c); }
  contains(c) { return this.s.has(c); }
  toggle(c, z) { const ac = z === undefined ? !this.s.has(c) : !!z; if (ac) this.s.add(c); else this.s.delete(c); return ac; }
}
class Oge {
  constructor(ad) {
    this.ad = ad; this.nitelik = {}; this.cocuklar = []; this.ust = null; this.dinleyici = {};
    this.classList = new Sinif(); this.style = {}; this._metin = ""; this.yakalanan = [];
  }
  setAttribute(k, v) {
    this.nitelik[k] = String(v);
    if (k === "class") {
      this.classList = new Sinif();
      String(v).split(/\s+/).filter(Boolean).forEach((c) => this.classList.add(c));
    }
  }
  getAttribute(k) { return this.nitelik[k]; }
  set id(v) { this.nitelik.id = v; }
  get id() { return this.nitelik.id; }
  appendChild(c) { c.ust = this; this.cocuklar.push(c); return c; }
  removeChild(c) { this.cocuklar = this.cocuklar.filter((x) => x !== c); c.ust = null; return c; }
  remove() { if (this.ust) this.ust.removeChild(this); }
  get firstChild() { return this.cocuklar[0] || null; }
  set textContent(v) { this._metin = String(v); this.cocuklar = []; }
  get textContent() { return this._metin; }
  empty() { this.cocuklar = []; }
  addClass(c) { this.classList.add(c); }
  addEventListener(t, f) { (this.dinleyici[t] = this.dinleyici[t] || []).push(f); }
  yay(t, o) {
    const olay = Object.assign({ preventDefault() {}, stopPropagation() {}, pointerId: 1 }, o);
    for (const f of this.dinleyici[t] || []) f(olay);
  }
  getBoundingClientRect() { return { left: 0, top: 0, width: 800, height: 600 }; }
  setPointerCapture(id) { this.yakalanan.push(id); }
  etiket(ad, sonuc = []) {
    if (this.ad === ad) sonuc.push(this);
    for (const c of this.cocuklar) c.etiket(ad, sonuc);
    return sonuc;
  }
}
const head = new Oge("head");
global.document = {
  head,
  createElement: (a) => new Oge(a),
  createElementNS: (_, a) => new Oge(a),
  getElementById: (id) => head.cocuklar.find((c) => c.id === id) || null,
};
const aralar = [];
global.window = { setInterval: (f, ms) => { aralar.push({ f, ms }); return aralar.length; } };

// ---------- sahte obsidian ----------
class Plugin {
  constructor(app) { this.app = app; this.olaylar = []; this.komutlar = []; this.gorunumler = {}; }
  async loadData() { return null; }
  registerView(t, f) { this.gorunumler[t] = f; }
  addRibbonIcon() {}
  addCommand(c) { this.komutlar.push(c); }
  registerEvent(e) { this.olaylar.push(e); }
  registerInterval() {}
}
class ItemView {
  constructor(leaf) { this.leaf = leaf; this.app = leaf.app; this.contentEl = new Oge("div"); }
}
const orijinal = Module._load;
Module._load = function (istek, ...r) {
  return istek === "obsidian" ? { Plugin, ItemView } : orijinal.call(this, istek, ...r);
};
const YhAgac = require(path.resolve(__dirname, "../../eklenti/yh-agac/main.js"));
Module._load = orijinal;

// ---------- yardımcılar ----------
const AGAC = "yol-haritasi/_durum/agac.json";
const CANLI = "yol-haritasi/_durum/kos_canli.json";
const AGAC_VERI = {
  dugumler: [
    { id: "A", ad: "Kök", kod: "KOK-1", not: "Kök.md", x: 0, y: 0, renk: "2", alt: 4 },
    { id: "B", ad: "Çocuk", kod: "MOT-GOR-3", not: "Alan/Çocuk.md", x: 300, y: 120, renk: "#ff0000", alt: 0 },
  ],
  cizgiler: [
    { kimden: "A", kime: "B", etiket: "" },
    { kimden: "A", kime: "YOK", etiket: "" },
    { kimden: "A", kime: "B", etiket: "bekler" },
  ],
};

function kur(dosyalar) {
  const acilan = [];
  const yaprak = [];
  const app = {
    vault: {
      adapter: {
        exists: async (y) => y in dosyalar,
        read: async (y) => dosyalar[y],
      },
      on(ad) { return { ad, f: arguments[1] }; },
    },
    workspace: {
      openLinkText: (...a) => acilan.push(a),
      getLeavesOfType: () => yaprak,
      getLeaf: () => ({ setViewState: async () => {} }),
      revealLeaf() {},
    },
  };
  return { app, leaf: { app }, acilan, yaprak, dosyalar };
}

async function gorunum(dosyalar) {
  const o = kur(dosyalar);
  const ek = new YhAgac(o.app);
  await ek.onload();
  const g = ek.gorunumler["yh-agac-gorunum"](o.leaf);
  o.yaprak.push({ view: g });
  await g.onOpen();
  return Object.assign(o, { ek, g });
}
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const daire = (g) => g.svg.etiket("circle");

// ---------- sınamalar ----------
test("ağaç çizilir: düğüm, geçerli çizgiler, renk, boy", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify(AGAC_VERI) });
  const d = daire(g);
  assert.equal(d.length, 2);
  assert.equal(g.svg.etiket("path").length, 2, "kimliği olmayan hedefli çizgi atlanır");
  assert.ok(d[0].classList.contains("yh-agac-r2"));
  assert.equal(d[1].style.fill, "#ff0000");
  assert.ok(Number(d[0].getAttribute("r")) > Number(d[1].getAttribute("r")), "alt maddesi çok olan düğüm büyük");
  assert.equal(g.mesaj.textContent, "");
  assert.equal(g.svg.etiket("path").filter((p) => p.classList.contains("yh-agac-bekler")).length, 1);
});

test("dosya yok / bozuk JSON / boş ağaç: mesaj", async () => {
  let o = await gorunum({});
  assert.match(o.g.mesaj.textContent, /Dosya yok/);
  o = await gorunum({ [AGAC]: "{bozuk" });
  assert.match(o.g.mesaj.textContent, /bozuk JSON/);
  o = await gorunum({ [AGAC]: JSON.stringify({ dugumler: [] }) });
  assert.match(o.g.mesaj.textContent, /düğüm yok/);
});

test("canlı vurgu: sürüyor, sonra biter; bayat ve bozuk dosya vurgu vermez", async () => {
  const simdi = Date.now() / 1000;
  const { g, dosyalar } = await gorunum({
    [AGAC]: JSON.stringify(AGAC_VERI),
    [CANLI]: JSON.stringify({ madde: { id: "x", kod: "mot-gor-3" }, guncelleme: simdi }),
  });
  const [a, b] = daire(g);
  assert.ok(b.classList.contains("yh-agac-canli"), "kod büyük/küçük harf fark etmez");
  assert.ok(!a.classList.contains("yh-agac-canli"));
  delete dosyalar[CANLI]; // madde dosyadan kalktı
  await g.canliYukle();
  assert.ok(!b.classList.contains("yh-agac-canli"));
  assert.ok(b.classList.contains("yh-agac-bitti"), "biten yeşile döner");
  dosyalar[CANLI] = JSON.stringify({ madde: { id: "A" }, guncelleme: simdi - 7200 });
  await g.canliYukle();
  assert.ok(!a.classList.contains("yh-agac-canli"), "bayat dosya güvenilmez");
  dosyalar[CANLI] = "{bozuk";
  await g.canliYukle();
  assert.ok(!a.classList.contains("yh-agac-canli"));
});

test("tık nota açar; sürükleme düğümü taşır, not açmaz; Düzenle sıfırlar", async () => {
  const { g, acilan } = await gorunum({ [AGAC]: JSON.stringify(AGAC_VERI) });
  const grup = g.dugumGrubu[1].g;
  grup.yay("pointerdown", { clientX: 100, clientY: 100 });
  g.svg.yay("pointerup", {});
  assert.deepEqual(acilan, [["Alan/Çocuk", "", false]], ".md atılır, not açılır");

  const cx0 = Number(g.dugumGrubu[1].d._c.getAttribute("cx"));
  grup.yay("pointerdown", { clientX: 100, clientY: 100 });
  g.svg.yay("pointermove", { clientX: 160, clientY: 100 });
  g.svg.yay("pointerup", {});
  assert.equal(acilan.length, 1, "sürükleme not açmaz");
  assert.ok(Math.abs(Number(g.dugumGrubu[1].d._c.getAttribute("cx")) - (cx0 + 60 / g.donus.k)) < 1e-6);
  const yol = g.hatlar[0].p.getAttribute("d");

  const dugme = g.contentEl.cocuklar.find((x) => x.ad === "button");
  dugme.yay("click", {});
  assert.equal(Number(g.dugumGrubu[1].d._c.getAttribute("cx")), cx0, "Düzenle ilk yerleşime döner");
  assert.notEqual(g.hatlar[0].p.getAttribute("d"), yol);
});

test("tekerlek yakınlaştırır, sınırlar içinde", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify(AGAC_VERI) });
  const k0 = g.donus.k;
  g.svg.yay("wheel", { clientX: 400, clientY: 300, deltaY: -1 });
  assert.ok(g.donus.k > k0);
  for (let i = 0; i < 100; i++) g.svg.yay("wheel", { clientX: 0, clientY: 0, deltaY: 1 });
  assert.equal(g.donus.k, 0.1);
  assert.match(g.katman.getAttribute("transform"), /scale\(0\.1\)/);
});

test("üzerine gelince komşu parlar, gerisi solar", async () => {
  const veri = { dugumler: [...AGAC_VERI.dugumler, { id: "C", ad: "Yalnız", x: 0, y: 300 }], cizgiler: AGAC_VERI.cizgiler };
  const { g } = await gorunum({ [AGAC]: JSON.stringify(veri) });
  const [ga, gb, gc] = g.dugumGrubu.map((x) => x.g);
  ga.yay("pointerenter", {});
  assert.equal(gb.style.opacity, "");
  assert.equal(gc.style.opacity, "0.2");
  ga.yay("pointerleave", {});
  assert.equal(gc.style.opacity, "");
});

test("dosya değişince yenilenir (olay + bekleme)", async () => {
  const { g, ek, dosyalar } = await gorunum({ [AGAC]: JSON.stringify(AGAC_VERI) });
  dosyalar[AGAC] = JSON.stringify({ dugumler: [AGAC_VERI.dugumler[0]], cizgiler: [] });
  const raw = ek.olaylar.find((e) => e.ad === "raw");
  raw.f("başka/dosya.json");
  await bekle(260);
  assert.equal(daire(g).length, 2, "ilgisiz yol yenilemez");
  raw.f(AGAC);
  await bekle(260);
  assert.equal(daire(g).length, 1);
});

test("eklenti: komut, stil eklenir ve kapanışta kalkar, yedek yoklama kurulur", async () => {
  head.cocuklar = []; // önceki sınamaların biriktirdiği stiller
  const { ek } = await gorunum({});
  assert.ok(ek.komutlar.some((c) => c.id === "ac"));
  assert.ok(document.getElementById("yh-agac-canli-stil"));
  assert.ok(aralar.some((a) => a.ms === 5000));
  assert.equal(ek.canliYolu, CANLI);
  ek.onunload();
  assert.equal(document.getElementById("yh-agac-canli-stil"), null);
});
