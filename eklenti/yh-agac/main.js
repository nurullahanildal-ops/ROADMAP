/* yh-agac — soy ağacı görünümü. Bağımlılıksız düz JS, ağ yok.
 *
 * Girdi: <harita>/_durum/agac.json (MOT-GOR-2a yazar). Beklenen şekil:
 *   { "dugumler": [ { "id", "ad", "kod", "not", "x", "y", "duzey", "renk", "alt" } ],
 *     "cizgiler": [ { "kimden", "kime", "etiket" } ] }
 *   renk: canvas önayarı "1".."6", "#rrggbb" ya da boş; alt: alt madde sayısı (düğüm boyu); not: kasaya göre not yolu.
 * Düğüm x,y = canvas kutusunun sol üstü (genişlik 260, yükseklik 60); merkez buradan çıkarılır.
 *
 * Canlı vurgu (MOT-GOR-2g): aynı klasördeki kos_canli.json izlenir ({ madde: { id, kod }, guncelleme }).
 * Sürdüğü madde yanıp söner; madde dosyadan kalkınca (kaydet) düğüm yeşile döner. Dosya yok / bozuk / bayat: vurgu yok.
 */
const { Plugin, ItemView } = require("obsidian");

const GORUNUM = "yh-agac-gorunum";
const VARSAYILAN_YOL = "yol-haritasi/_durum/agac.json";
const SVG = "http://www.w3.org/2000/svg";
const KUTU_G = 260, KUTU_Y = 60;
const CANLI_DOSYA = "kos_canli.json";
const CANLI_BAYAT_SN = 3600; // son güncellemeden bu yana geçtiyse dosya güvenilmez (kos oturum_sn ile aynı varsayılan)
const STIL_ID = "yh-agac-canli-stil";
const STIL = `
.yh-agac-dugum.yh-agac-canli { stroke: var(--interactive-accent); stroke-width: 4; animation: yh-agac-yanip 1s ease-in-out infinite; }
.yh-agac-dugum.yh-agac-bitti { fill: var(--color-green); stroke: var(--color-green); stroke-width: 3; }
@keyframes yh-agac-yanip { 0%, 100% { opacity: 1; } 50% { opacity: 0.25; } }
`;

// Canlı dosya metninden sürdürülen maddeyi çıkar: { id, kod } (küçük harf) ya da null.
function canliMadde(metin, simdi) {
  let v;
  try { v = JSON.parse(metin); } catch (e) { return null; }
  if (!v || typeof v !== "object" || !v.madde || typeof v.madde !== "object") return null;
  const g = Number(v.guncelleme);
  if (g && simdi / 1000 - g > CANLI_BAYAT_SN) return null;
  const id = String(v.madde.id || "").toLowerCase(), kod = String(v.madde.kod || "").toLowerCase();
  return id || kod ? { id, kod } : null;
}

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
    this.canli = null;   // şu an sürdürülen madde { id, kod }
    this.bitenler = new Set(); // bu oturumda biten (yeşile dönen) düğüm kimlikleri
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
    this.konum = {};
    this.baglaFare();
    this.duzenleDugmesi();
    await this.yukle();
  }
  async onClose() { this.contentEl.empty(); }
  onResize() { if (this.sigacak && this.veri) this.sigdir(this.veri.dugumler || []); }

  // 'Düzenle': elle taşınan düğümleri bırakır, ağaç yerleşimine (agac.json x,y) döner.
  duzenleDugmesi() {
    const b = document.createElement("button");
    b.textContent = "Düzenle";
    b.title = "Düğümleri ağaç yerleşimine döndür";
    b.style.cssText = "position:absolute;top:8px;right:8px;z-index:2;";
    b.addEventListener("click", () => {
      this.konum = {};
      if (this.veri) this.ciz(true);
    });
    this.contentEl.style.position = "relative";
    this.contentEl.appendChild(b);
  }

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
      const s = this.sur;
      if (s) {
        const dx = o.clientX - s.x, dy = o.clientY - s.y;
        if (!s.tasindi && Math.hypot(dx, dy) < 4) return;
        s.tasindi = true;
        const d = s.dugum, k = this.donus.k;
        d._cx = s.cx + dx / k;
        d._cy = s.cy + dy / k;
        this.konum[d.id] = { cx: d._cx, cy: d._cy };
        this.yerlestir(d);
        return;
      }
      if (!tut) return;
      this.donus.x = tut.dx + o.clientX - tut.x;
      this.donus.y = tut.dy + o.clientY - tut.y;
      this.uygula();
    });
    const birak = () => {
      const s = this.sur;
      this.sur = null;
      if (s && !s.tasindi) this.notAc(s.dugum);
      tut = null;
      svg.classList.remove("yh-agac-tutuluyor");
    };
    svg.addEventListener("pointerup", birak);
    svg.addEventListener("pointercancel", birak);
  }

  notAc(d) {
    if (d.not) this.app.workspace.openLinkText(String(d.not).replace(/\.md$/, ""), "", false);
  }

  // Düğümün ve ona bağlı çizgilerin yerini güncelle (sürüklerken).
  yerlestir(d) {
    d._c.setAttribute("cx", d._cx);
    d._c.setAttribute("cy", d._cy);
    d._ad.setAttribute("x", d._cx);
    d._ad.setAttribute("y", d._cy + d._r + 14);
    for (const c of this.hatlar || []) {
      if (c.a === d || c.b === d) c.p.setAttribute("d", this.egri(c.a, c.b));
    }
  }

  egri(a, b) {
    const orta = (a._cy + b._cy) / 2;
    return `M ${a._cx} ${a._cy + a._r} C ${a._cx} ${orta}, ${b._cx} ${orta}, ${b._cx} ${b._cy - b._r}`;
  }

  // Üzerine gelince düğüm + komşuları parlak, gerisi soluk.
  vurgula(d) {
    const komsu = new Set(d ? [d.id] : []);
    if (d) for (const c of this.hatlar || []) {
      if (c.a === d) komsu.add(c.b.id);
      if (c.b === d) komsu.add(c.a.id);
    }
    for (const x of this.dugumGrubu || []) {
      x.g.style.opacity = !d || komsu.has(x.d.id) ? "" : "0.2";
    }
    for (const c of this.hatlar || []) {
      c.p.style.opacity = !d || c.a === d || c.b === d ? "" : "0.1";
    }
  }

  // Düğüm canlı maddeye karşılık geliyor mu (kimlik ya da kod, büyük/küçük harf fark etmez).
  canliMi(d, c) {
    if (!c) return false;
    return (c.id && String(d.id).toLowerCase() === c.id) || (c.kod && String(d.kod || "").toLowerCase() === c.kod);
  }

  // Canlı durumu al: önceki madde gitmişse (ya da değişmişse) o düğüm biter. Çizimi yeniden kurmadan sınıfları günceller.
  canliGuncelle(yeni) {
    const eski = this.canli;
    const ayni = eski && yeni && eski.id === yeni.id && eski.kod === yeni.kod;
    if (eski && !ayni) {
      for (const x of this.dugumGrubu || []) if (this.canliMi(x.d, eski)) this.bitenler.add(x.d.id);
    }
    if (yeni) for (const x of this.dugumGrubu || []) if (this.canliMi(x.d, yeni)) this.bitenler.delete(x.d.id);
    this.canli = yeni;
    this.canliBoya();
  }

  canliBoya() {
    for (const x of this.dugumGrubu || []) {
      x.d._c.classList.toggle("yh-agac-canli", this.canliMi(x.d, this.canli));
      x.d._c.classList.toggle("yh-agac-bitti", this.bitenler.has(x.d.id));
    }
  }

  async canliYukle() {
    const yol = this.eklenti.canliYolu;
    let c = null;
    try {
      if (await this.app.vault.adapter.exists(yol)) c = canliMadde(await this.app.vault.adapter.read(yol), Date.now());
    } catch (e) { c = null; }
    this.canliGuncelle(c);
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
    this.bitenler.clear(); // yeni ağaç: gerçek renkler zaten güncel
    this.ciz(!this.cizildi);
    await this.canliYukle();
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
      const k = this.konum[d.id];
      d._cx = k ? k.cx : (Number(d.x) || 0) + KUTU_G / 2;
      d._cy = k ? k.cy : (Number(d.y) || 0) + KUTU_Y / 2;
      kimlik[d.id] = d;
    }
    this.hatlar = [];
    this.dugumGrubu = [];
    const cizgiler = el("g", {}, this.katman);
    for (const c of v.cizgiler || []) {
      const a = kimlik[c.kimden], b = kimlik[c.kime];
      if (!a || !b) continue;
      const bekler = !!c.etiket;
      const p = el("path", { d: this.egri(a, b), class: "yh-agac-cizgi" + (bekler ? " yh-agac-bekler" : "") }, cizgiler);
      if (bekler) { const t = el("title", {}, p); t.textContent = c.etiket; }
      this.hatlar.push({ a, b, p });
    }
    for (const d of dugumler) {
      const g = el("g", { class: "yh-agac-dugum-grup" }, this.katman);
      g.style.cursor = "pointer";
      const renk = String(d.renk || "").trim();
      const n = /^[1-6]$/.test(renk) ? renk : "";
      const c = el("circle", { cx: d._cx, cy: d._cy, r: d._r, class: "yh-agac-dugum" + (n ? ` yh-agac-r${n}` : "") }, g);
      if (/^#[0-9a-fA-F]{3,8}$/.test(renk)) c.style.fill = renk;
      const ad = el("text", { x: d._cx, y: d._cy + d._r + 14, class: "yh-agac-ad" }, g);
      ad.textContent = d.ad || d.id;
      d._c = c; d._ad = ad;
      this.dugumGrubu.push({ g, d });
      g.addEventListener("pointerdown", (o) => {
        o.stopPropagation();
        this.sur = { dugum: d, x: o.clientX, y: o.clientY, cx: d._cx, cy: d._cy, tasindi: false };
        this.svg.setPointerCapture(o.pointerId);
      });
      g.addEventListener("pointerenter", () => this.vurgula(d));
      g.addEventListener("pointerleave", () => this.vurgula(null));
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
  get canliYolu() { const i = this.agacYolu.lastIndexOf("/"); return (i < 0 ? "" : this.agacYolu.slice(0, i + 1)) + CANLI_DOSYA; }

  async onload() {
    this.ayar = (await this.loadData()) || {};
    this.registerView(GORUNUM, (leaf) => new AgacGorunumu(leaf, this));
    this.addRibbonIcon("git-fork", "Soy ağacı", () => this.ac());
    this.addCommand({ id: "ac", name: "Soy ağacını aç", callback: () => this.ac() });
    // json kasada indekslenmez: ham olay + değişiklik olayı, ikisi de.
    const yenile = (yol) => {
      if (yol === this.agacYolu) this.hepsiniYenile();
      else if (yol === this.canliYolu) this.canliYenile();
    };
    this.registerEvent(this.app.vault.on("raw", yenile));
    this.registerEvent(this.app.vault.on("modify", (f) => yenile(f.path)));
    this.registerEvent(this.app.vault.on("delete", (f) => yenile(f.path)));
    // Silinme olayı her platformda gelmeyebilir; bayatlık da zamanla oluşur: yedek yoklama.
    this.registerInterval(window.setInterval(() => this.canliYenile(), 5000));
    const st = document.createElement("style");
    st.id = STIL_ID;
    st.textContent = STIL;
    document.head.appendChild(st);
  }

  canliYenile() {
    clearTimeout(this._canliZaman);
    this._canliZaman = setTimeout(() => {
      for (const leaf of this.app.workspace.getLeavesOfType(GORUNUM)) {
        if (leaf.view && leaf.view.canliYukle) leaf.view.canliYukle();
      }
    }, 100);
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

  onunload() {
    clearTimeout(this._zamanlayici);
    clearTimeout(this._canliZaman);
    const st = document.getElementById(STIL_ID);
    if (st) st.remove();
  }
};
