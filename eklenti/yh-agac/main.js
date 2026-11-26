/* yh-agac — soy ağacı görünümü. Bağımlılıksız düz JS, ağ yok.
 *
 * Girdi: <harita>/_durum/agac.json (MOT-GOR-2a yazar). Beklenen şekil:
 *   { "dugumler": [ { "id", "ad", "kod", "not", "x", "y", "duzey", "renk", "alt" } ],
 *     "cizgiler": [ { "kimden", "kime", "etiket" } ] }
 *   renk: canvas önayarı "1".."6", "#rrggbb" ya da boş; alt: alt madde sayısı (düğüm boyu); not: kasaya göre not yolu.
 * Düğüm x,y = canvas kutusunun sol üstü (genişlik 260, yükseklik 60); merkez buradan çıkarılır.
 */
const { Plugin, ItemView } = require("obsidian");

const GORUNUM = "yh-agac-gorunum";
const VARSAYILAN_YOL = "yol-haritasi/_durum/agac.json";
const SVG = "http://www.w3.org/2000/svg";
const KUTU_G = 260, KUTU_Y = 60;

function el(ad, nitelik, ust) {
  const e = document.createElementNS(SVG, ad);
  for (const k in nitelik || {}) e.setAttribute(k, nitelik[k]);
  if (ust) ust.appendChild(e);
  return e;
}

class AgacGorunumu extends ItemView {
  constructor(leaf, eklenti) {
    super(leaf);
    this.eklenti = eklenti;
    this.donus = { x: 0, y: 0, k: 1 };
    this.veri = null;
  }
  getViewType() { return GORUNUM; }
  getDisplayText() { return "Soy ağacı"; }
  getIcon() { return "git-fork"; }

  async onOpen() {
    this.contentEl.empty();
    this.contentEl.addClass("yh-agac-gorunum");
    this.svg = el("svg", { class: "yh-agac-svg" });
    this.contentEl.appendChild(this.svg);
    this.katman = el("g", {}, this.svg);
    this.mesaj = el("text", { x: 20, y: 40, class: "yh-agac-mesaj" }, this.svg);
    this.baglaFare();
    await this.yukle();
  }
  async onClose() { this.contentEl.empty(); }
  onResize() { if (this.sigacak && this.veri) this.sigdir(this.veri.dugumler || []); }

  baglaFare() {
    const svg = this.svg;
    svg.addEventListener("wheel", (o) => {
      o.preventDefault();
      const r = svg.getBoundingClientRect();
      const px = o.clientX - r.left, py = o.clientY - r.top;
      const d = this.donus;
      const k = Math.min(4, Math.max(0.1, d.k * (o.deltaY < 0 ? 1.15 : 1 / 1.15)));
      d.x = px - ((px - d.x) / d.k) * k;
      d.y = py - ((py - d.y) / d.k) * k;
      d.k = k;
      this.uygula();
    }, { passive: false });
    let tut = null;
    svg.addEventListener("pointerdown", (o) => {
      tut = { x: o.clientX, y: o.clientY, dx: this.donus.x, dy: this.donus.y };
      svg.setPointerCapture(o.pointerId);
      svg.classList.add("yh-agac-tutuluyor");
    });
    svg.addEventListener("pointermove", (o) => {
      if (!tut) return;
      this.donus.x = tut.dx + o.clientX - tut.x;
      this.donus.y = tut.dy + o.clientY - tut.y;
      this.uygula();
    });
    const birak = () => { tut = null; svg.classList.remove("yh-agac-tutuluyor"); };
    svg.addEventListener("pointerup", birak);
    svg.addEventListener("pointercancel", birak);
  }

  uygula() {
    const d = this.donus;
    this.katman.setAttribute("transform", `translate(${d.x} ${d.y}) scale(${d.k})`);
  }

  async yukle() {
    const yol = this.eklenti.agacYolu;
    let metin = null;
    try {
      if (await this.app.vault.adapter.exists(yol)) metin = await this.app.vault.adapter.read(yol);
    } catch (e) { metin = null; }
    if (metin === null) return this.bos(`Dosya yok: ${yol}. Önce 'yh uret' çalıştır.`);
    try { this.veri = JSON.parse(metin); } catch (e) { return this.bos(`Dosya okunamadı (bozuk JSON): ${yol}`); }
    this.ciz(!this.cizildi);
  }

  bos(mesaj) {
    this.veri = null;
    this.temizle();
    this.mesaj.textContent = mesaj;
  }

  temizle() {
    while (this.katman.firstChild) this.katman.removeChild(this.katman.firstChild);
  }

  ciz(ilk) {
    const v = this.veri || {};
    const dugumler = v.dugumler || [];
    if (!dugumler.length) return this.bos("Ağaçta düğüm yok.");
    this.temizle();
    this.mesaj.textContent = "";
    const kimlik = {};
    for (const d of dugumler) {
      const alt = Number(d.alt) || 0;
      d._r = 16 + 7 * Math.sqrt(alt);
      d._cx = (Number(d.x) || 0) + KUTU_G / 2;
      d._cy = (Number(d.y) || 0) + KUTU_Y / 2;
      kimlik[d.id] = d;
    }
    const cizgiler = el("g", {}, this.katman);
    for (const c of v.cizgiler || []) {
      const a = kimlik[c.kimden], b = kimlik[c.kime];
      if (!a || !b) continue;
      const bekler = !!c.etiket;
      const orta = (a._cy + b._cy) / 2;
      const yol = `M ${a._cx} ${a._cy + a._r} C ${a._cx} ${orta}, ${b._cx} ${orta}, ${b._cx} ${b._cy - b._r}`;
      const p = el("path", { d: yol, class: "yh-agac-cizgi" + (bekler ? " yh-agac-bekler" : "") }, cizgiler);
      if (bekler) { const t = el("title", {}, p); t.textContent = c.etiket; }
    }
    for (const d of dugumler) {
      const g = el("g", { class: "yh-agac-dugum-grup" }, this.katman);
      const renk = String(d.renk || "").trim();
      const n = /^[1-6]$/.test(renk) ? renk : "";
      const c = el("circle", { cx: d._cx, cy: d._cy, r: d._r, class: "yh-agac-dugum" + (n ? ` yh-agac-r${n}` : "") }, g);
      if (/^#[0-9a-fA-F]{3,8}$/.test(renk)) c.style.fill = renk;
      const ad = el("text", { x: d._cx, y: d._cy + d._r + 14, class: "yh-agac-ad" }, g);
      ad.textContent = d.ad || d.id;
      const ipucu = el("title", {}, g);
      ipucu.textContent = [d.kod, d.ad].filter(Boolean).join(" · ");
    }
    if (ilk) { this.cizildi = true; this.sigdir(dugumler); } else this.uygula();
  }

  sigdir(dugumler) {
    const r = this.svg.getBoundingClientRect();
    // Görünüm henüz yerleşmediyse (boy 0) sığdırma onResize'a kalır.
    this.sigacak = !(r.width > 0 && r.height > 0);
    if (this.sigacak) return;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const d of dugumler) {
      x0 = Math.min(x0, d._cx - d._r); x1 = Math.max(x1, d._cx + d._r);
      y0 = Math.min(y0, d._cy - d._r); y1 = Math.max(y1, d._cy + d._r + 20);
    }
    const g = r.width, h = r.height;
    const k = Math.min(1, g / (x1 - x0 + 80), h / (y1 - y0 + 80));
    this.donus = { k, x: (g - (x1 - x0) * k) / 2 - x0 * k, y: 40 - y0 * k };
    this.uygula();
  }
}

module.exports = class YhAgac extends Plugin {
  get agacYolu() { return (this.ayar && this.ayar.yol) || VARSAYILAN_YOL; }

  async onload() {
    this.ayar = (await this.loadData()) || {};
    this.registerView(GORUNUM, (leaf) => new AgacGorunumu(leaf, this));
    this.addRibbonIcon("git-fork", "Soy ağacı", () => this.ac());
    this.addCommand({ id: "ac", name: "Soy ağacını aç", callback: () => this.ac() });
    // json kasada indekslenmez: ham olay + değişiklik olayı, ikisi de.
    const yenile = (yol) => { if (yol === this.agacYolu) this.hepsiniYenile(); };
    this.registerEvent(this.app.vault.on("raw", yenile));
    this.registerEvent(this.app.vault.on("modify", (f) => yenile(f.path)));
  }

  hepsiniYenile() {
    clearTimeout(this._zamanlayici);
    this._zamanlayici = setTimeout(() => {
      for (const leaf of this.app.workspace.getLeavesOfType(GORUNUM)) {
        if (leaf.view && leaf.view.yukle) leaf.view.yukle();
      }
    }, 200);
  }

  async ac() {
    let leaf = this.app.workspace.getLeavesOfType(GORUNUM)[0];
    if (!leaf) {
      leaf = this.app.workspace.getLeaf("tab");
      await leaf.setViewState({ type: GORUNUM, active: true });
    }
    this.app.workspace.revealLeaf(leaf);
  }

  onunload() { clearTimeout(this._zamanlayici); }
};
