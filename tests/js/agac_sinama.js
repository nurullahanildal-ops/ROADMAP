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

// ---------- sunum görünümü (MOT-GOR-5d) ----------
const mad = (kod, durum, ekstra = {}) => ({
  kod, id: kod.toLowerCase(), numara: "1", baslik: "Başlık " + kod, sade: "Sade " + kod, durum, havuz: false,
  kilometre: "", bagimli: [], simdi: false, biten: durum === "bitti" ? 1 : 0, toplam: 1, yuzde: durum === "bitti" ? 100 : 0, alt: [], ...ekstra,
});
const SUNUM = {
  proje: { ad: "deneme", biten: 2, toplam: 4, yuzde: 50 },
  simdi: { kod: "B-2", baslik: "Uzun başlık", sade: "Şimdi bunu yapıyoruz", kilometre: "" },
  kilometreler: [
    { ad: "Temel", biten: 2, toplam: 2, yuzde: 100, durum: "gecildi" },
    { ad: "Sunum", biten: 0, toplam: 2, yuzde: 0, durum: "simdi" },
    { ad: "Son", biten: 0, toplam: 0, yuzde: 0, durum: "ileri" },
  ],
  anadallar: [
    { kod: "A", ad: "Arayüz", biten: 2, toplam: 2, yuzde: 100, simdi: false, alanlar: [
      { kod: "A-1", ad: "Ekran", not: "Ekran.md", biten: 2, toplam: 2, yuzde: 100, simdi: false, maddeler: [mad("A-1a", "bitti"), mad("A-1b", "bitti")] },
    ] },
    { kod: "B", ad: "Veri", biten: 0, toplam: 2, yuzde: 0, simdi: true, alanlar: [
      { kod: "B-1", ad: "Okuma", not: "Okuma.md", biten: 0, toplam: 1, yuzde: 0, simdi: false, maddeler: [mad("B-1a", "bekliyor")] },
      { kod: "B-2", ad: "Yazma", not: "Yazma.md", biten: 0, toplam: 1, yuzde: 0, simdi: true, maddeler: [mad("B-2", "yapiliyor", { simdi: true, alt: [mad("B-2a", "bekliyor")] })] },
    ] },
  ],
};
const SUNUM_VERI = { ...AGAC_VERI, sunum: SUNUM };
const hepsi = (o, f, s = []) => { if (f(o)) s.push(o); o.cocuklar.forEach((c) => hepsi(c, f, s)); return s; };
const sinifli = (g, sinif) => hepsi(g.panel, (o) => o.classList.contains(sinif));
const seritler = (g) => sinifli(g, "yh-agac-serit");
const yazilar = (g) => hepsi(g.panel, () => true).map((o) => o.textContent).join("|");

test("sunum: varsayılan görünüm, yol durakları, Buradasın, yüzdeler, renk anahtarı", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify(SUNUM_VERI) });
  assert.equal(g.panel.style.display, "");
  assert.equal(g.svg.style.display, "none");
  const duraklar = sinifli(g, "yh-agac-durak");
  assert.deepEqual(duraklar.map((d) => ["gecildi", "simdi", "ileri"].find((c) => d.classList.contains("yh-agac-" + c))), ["gecildi", "simdi", "ileri"]);
  const burada = sinifli(g, "yh-agac-burada");
  assert.equal(burada.length, 1, "Buradasın tek");
  assert.ok(burada[0].ust.classList.contains("yh-agac-simdi"));
  assert.match(yazilar(g), /Buradasın: Şimdi bunu yapıyoruz/, "sade satır üstte");
  assert.match(sinifli(g, "yh-agac-genel-yuzde")[0].textContent, /^%50 \(2\/4\)$/);
  assert.deepEqual(sinifli(g, "yh-agac-dal-yuzde").map((x) => x.textContent), ["%100 (2/2)", "%0 (0/2)"]);
  assert.equal(sinifli(g, "yh-agac-anahtar-oge").length, 5, "renk anahtarı");
  assert.equal(seritler(g).length, 2);
  assert.equal(sinifli(g, "yh-agac-kutu").length, 5, "her madde (alt dahil) bir kutu");
  assert.equal(sinifli(g, "yh-agac-kutu").filter((k) => k.classList.contains("yh-agac-d-bitti")).length, 2);
});

test("sunum: yol durağı kilometre yoksa ana daldan türer", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify({ ...AGAC_VERI, sunum: { ...SUNUM, kilometreler: [] } }) });
  const d = sinifli(g, "yh-agac-durak");
  assert.equal(d.length, 2);
  assert.ok(d[0].classList.contains("yh-agac-gecildi") && d[1].classList.contains("yh-agac-simdi"));
});

test("sunum: ana dala tık seçer, öbürleri hayalet; yine tık kaldırır", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify(SUNUM_VERI) });
  seritler(g)[1].yay("click", {});
  let s = seritler(g);
  assert.ok(s[1].classList.contains("yh-agac-secili"));
  assert.ok(s[0].classList.contains("yh-agac-hayalet"));
  assert.equal(s[0].style.opacity, "0.2");
  assert.equal(s[1].style.opacity, undefined);
  seritler(g)[1].yay("click", {});
  s = seritler(g);
  assert.ok(s.every((x) => !x.classList.contains("yh-agac-hayalet") && !x.classList.contains("yh-agac-secili")));
});

test("sunum: alt dala (alana) tık yalnız o alanın maddelerini gösterir; kod yalnız üzerine gelince", async () => {
  const { g, acilan } = await gorunum({ [AGAC]: JSON.stringify(SUNUM_VERI) });
  const alanlar = sinifli(g, "yh-agac-alan");
  assert.equal(alanlar.length, 3);
  alanlar[2].yay("click", {}); // Yazma
  assert.deepEqual(g.secim, { dal: "B", alan: "Yazma.md" });
  assert.equal(sinifli(g, "yh-agac-alan").length, 1, "yalnız seçilen alan");
  const satirlar = sinifli(g, "yh-agac-m");
  assert.deepEqual(satirlar.map((x) => x.getAttribute("title").split(" · ")[0]), ["B-2", "B-2a"], "kod title'da");
  const yazi = sinifli(g, "yh-agac-m-sade").map((o) => o.textContent);
  assert.deepEqual(yazi, ["Sade B-2", "Sade B-2a"], "satırda kod yok, sade var");
  assert.ok(seritler(g)[0].classList.contains("yh-agac-hayalet"));
  satirlar[0].yay("click", {});
  assert.deepEqual(acilan, [["Yazma", "", false]], "madde alan notunu açar");
  sinifli(g, "yh-agac-geri")[0].yay("click", {});
  assert.deepEqual(g.secim, { dal: "B", alan: "" });
  assert.equal(sinifli(g, "yh-agac-alan").length, 3, "geri: alanlar yine görünür");
});

test("sunum: Ağaç/Sunum düğmesi görünümü değiştirir; sunum verisi yoksa ağaç ve düğme gizli", async () => {
  const { g } = await gorunum({ [AGAC]: JSON.stringify(SUNUM_VERI) });
  const dugme = g.contentEl.cocuklar.filter((x) => x.ad === "button")[1];
  dugme.yay("click", {});
  assert.equal(g.panel.style.display, "none");
  assert.equal(g.svg.style.display, "");
  assert.equal(daire(g).length, 2, "ağaç hâlâ çizili (sürükleme, not açma korunur)");
  dugme.yay("click", {});
  assert.equal(g.panel.style.display, "");
  const o = await gorunum({ [AGAC]: JSON.stringify(AGAC_VERI) });
  assert.equal(o.g.panel.style.display, "none");
  assert.equal(o.g.modDugmesi.style.display, "none");
});

test("sunum: canlı vurgu madde kutusunda yanar, biten yeşile döner", async () => {
  const { g, dosyalar } = await gorunum({
    [AGAC]: JSON.stringify(SUNUM_VERI),
    [CANLI]: JSON.stringify({ madde: { id: "b-2", kod: "B-2" }, guncelleme: Date.now() / 1000 }),
  });
  const canli = () => sinifli(g, "yh-agac-kutu").filter((k) => k.classList.contains("yh-agac-canli"));
  assert.equal(canli().length, 1);
  assert.match(canli()[0].getAttribute("title"), /^B-2/);
  delete dosyalar[CANLI];
  await g.canliYukle();
  assert.equal(canli().length, 0);
  assert.equal(sinifli(g, "yh-agac-kutu").filter((k) => k.classList.contains("yh-agac-bitti")).length, 1);
});

test("sunum: obsidian://yh-agac adresi görünümü açar, dal seçili gelir; dış istek yok", async () => {
  const o = kur({ [AGAC]: JSON.stringify(SUNUM_VERI) });
  const ek = new YhAgac(o.app);
  const isleyiciler = {};
  ek.registerObsidianProtocolHandler = (ad, f) => { isleyiciler[ad] = f; };
  let acik = null;
  o.app.workspace.getLeaf = () => ({
    setViewState: async (d) => {
      acik = d;
      const g = ek.gorunumler["yh-agac-gorunum"](o.leaf);
      o.yaprak.push({ view: g });
      await g.onOpen();
    },
  });
  await ek.onload();
  assert.ok(isleyiciler["yh-agac"]);
  await isleyiciler["yh-agac"]({ action: "yh-agac", vault: "k", dal: "B" });
  assert.equal(acik.type, "yh-agac-gorunum");
  const g = o.yaprak[0].view;
  assert.deepEqual(g.secim, { dal: "B", alan: "" });
  assert.ok(seritler(g)[0].classList.contains("yh-agac-hayalet"));
  await isleyiciler["yh-agac"]({ action: "yh-agac", dal: "A" }); // açık görünüm: seçimi değiştirir
  assert.equal(g.secim.dal, "A");
  const kaynak = require("node:fs").readFileSync(path.resolve(__dirname, "../../eklenti/yh-agac/main.js"), "utf8");
  assert.ok(!/\bfetch\s*\(|XMLHttpRequest|https?:\/\/(?!www\.w3\.org)/.test(kaynak), "dış istek yok");
});
