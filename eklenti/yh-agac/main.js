/* yh-agac — soy ağacı görünümü. Bağımlılıksız düz JS, ağ yok.
 *
 * Girdi: <harita>/_durum/agac.json (MOT-GOR-2a yazar). Beklenen şekil:
 *   { "dugumler": [ { "id", "ad", "kod", "not", "x", "y", "duzey", "renk", "alt" } ],
 *     "cizgiler": [ { "kimden", "kime", "etiket" } ] }
 *   renk: canvas önayarı "1".."6", "#rrggbb" ya da boş; alt: alt madde sayısı (düğüm boyu); not: kasaya göre not yolu.
 * Düğüm x,y = canvas kutusunun sol üstü (genişlik 260, yükseklik 60); merkez buradan çıkarılır.
 *
 * Sunum görünümü (MOT-GOR-5d): agac.json'daki `sunum` anahtarından çizilir (yol durakları, ana dal şeritleri, alan, madde, yüzdeler).
 * `sunum` yoksa ya da 'Ağaç' düğmesiyle soy ağacı görünür. Ana dala tık: öbürleri hayalet; alana tık: yalnız o alanın maddeleri.
 * obsidian://yh-agac adresi görünümü açar (dal=KOD ile o dal seçili). Dış istek yok.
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
.yh-agac-sunum { position: absolute; inset: 0; overflow: auto; padding: 14px 18px 40px; font-size: 13px; }
.yh-agac-ust { display: flex; gap: 14px; align-items: baseline; flex-wrap: wrap; padding-right: 150px; }
.yh-agac-ust .yh-agac-proje { font-size: 18px; font-weight: 600; }
.yh-agac-cubuk { height: 8px; border-radius: 4px; background: var(--background-modifier-border); overflow: hidden; min-width: 80px; }
.yh-agac-cubuk > div { height: 100%; background: var(--color-green); }
.yh-agac-ust .yh-agac-cubuk { width: 220px; }
.yh-agac-simdi-satir { margin: 8px 0; color: var(--text-normal); font-weight: 500; }
.yh-agac-anahtar { display: flex; gap: 12px; flex-wrap: wrap; margin: 6px 0 12px; color: var(--text-muted); }
.yh-agac-anahtar span.yh-agac-nokta { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
.yh-agac-yol { display: flex; align-items: flex-start; margin: 10px 0 18px; overflow-x: auto; }
.yh-agac-durak { flex: 1 0 110px; text-align: center; position: relative; padding-top: 18px; color: var(--text-faint); }
.yh-agac-durak::before { content: ""; position: absolute; top: 5px; left: 0; right: 0; height: 3px; background: var(--background-modifier-border); }
.yh-agac-durak::after { content: ""; position: absolute; top: 0; left: calc(50% - 7px); width: 14px; height: 14px; border-radius: 50%; background: var(--background-modifier-border); }
.yh-agac-durak.yh-agac-gecildi { color: var(--color-green); }
.yh-agac-durak.yh-agac-gecildi::before, .yh-agac-durak.yh-agac-gecildi::after { background: var(--color-green); }
.yh-agac-durak.yh-agac-simdi { color: var(--text-normal); font-weight: 600; }
.yh-agac-durak.yh-agac-simdi::after { background: var(--interactive-accent); }
.yh-agac-burada { display: block; color: var(--interactive-accent); font-size: 11px; }
.yh-agac-serit { border: 1px solid var(--background-modifier-border); border-radius: 8px; margin: 10px 0; padding: 8px 10px; cursor: pointer; }
.yh-agac-serit.yh-agac-hayalet { opacity: 0.2; }
.yh-agac-serit.yh-agac-secili { border-color: var(--interactive-accent); }
.yh-agac-serit-baslik { display: flex; gap: 10px; align-items: center; font-weight: 600; }
.yh-agac-serit-baslik .yh-agac-cubuk { width: 140px; }
.yh-agac-alanlar { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.yh-agac-alan { border: 1px solid var(--background-modifier-border); border-radius: 6px; padding: 5px 8px; min-width: 150px; max-width: 360px; }
.yh-agac-alan.yh-agac-simdi { border-color: var(--interactive-accent); }
.yh-agac-alan-ad { font-weight: 500; margin-bottom: 4px; }
.yh-agac-kutular { display: flex; flex-wrap: wrap; gap: 3px; margin-top: 4px; }
.yh-agac-kutu { width: 10px; height: 10px; border-radius: 2px; background: var(--background-modifier-border); }
.yh-agac-m { display: flex; gap: 8px; align-items: baseline; padding: 2px 0; cursor: pointer; }
.yh-agac-m .yh-agac-nokta { flex: 0 0 auto; width: 10px; height: 10px; border-radius: 50%; background: var(--background-modifier-border); }
.yh-agac-alt { margin-left: 18px; }
.yh-agac-d-bitti { background: var(--color-green) !important; }
.yh-agac-d-yapiliyor { background: var(--interactive-accent) !important; }
.yh-agac-d-engelli { background: var(--color-red) !important; }
.yh-agac-d-karar { background: var(--color-orange) !important; }
.yh-agac-d-iptal { background: var(--text-faint) !important; opacity: 0.4; }
.yh-agac-m.yh-agac-canli, .yh-agac-kutu.yh-agac-canli { animation: yh-agac-yanip 1s ease-in-out infinite; outline: 2px solid var(--interactive-accent); }
.yh-agac-geri { margin-bottom: 6px; }
`;
const DURUM_AD = [["bitti", "bitti"], ["yapiliyor", "yapılıyor"], ["bekliyor", "bekliyor / ileride"], ["engelli", "engelli"], ["karar", "karar bekliyor"]];

function sadeMetin(m) {
  const t = String(m.sade || m.baslik || m.kod || "").trim();
  return t.length > 90 ? t.slice(0, 89) + "…" : t;
}

// Yol durakları: kilometreler; yoksa ana dallar. { ad, yuzde, durum: gecildi | simdi | ileri }
function yolDuraklari(s) {
  const km = s.kilometreler || [];
  if (km.length) return km.map((k) => ({ ad: k.ad, yuzde: k.yuzde, durum: k.durum }));
  return (s.anadallar || []).map((d) => ({ ad: d.ad, yuzde: d.yuzde, durum: d.toplam && d.biten === d.toplam ? "gecildi" : d.simdi ? "simdi" : "ileri" }));
}

function h(ad, sinif, ust, metin) {
  const e = document.createElement(ad);
  if (sinif) e.setAttribute("class", sinif);
  if (metin !== undefined) e.textContent = metin;
  if (ust) ust.appendChild(e);
  return e;
}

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
    this.mod = "sunum";  // sunum | agac (agac.json'da `sunum` yoksa her zaman agac)
    this.secim = { dal: "", alan: "" }; // sunumda seçili ana dal kodu / alan notu
    this.sunumGrubu = []; // sunumdaki madde öğeleri: { e, d: { id, kod } }
    this.notlar = {};     // madde kodu > alan notu (tıkla not aç)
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
    this.panel = h("div", "yh-agac-sunum", this.contentEl);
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
    const m = document.createElement("button");
    m.textContent = "Ağaç";
    m.title = "Sunum ile soy ağacı arasında geç";
    m.style.cssText = "position:absolute;top:8px;right:80px;z-index:2;";
    m.addEventListener("click", () => {
      this.mod = this.mod === "sunum" ? "agac" : "sunum";
      this.goster();
    });
    this.modDugmesi = m;
    this.contentEl.appendChild(m);
  }

  // Hangi görünüm açık: sunum yalnız `sunum` verisi varken.
  sunumVar() { return !!(this.veri && this.veri.sunum && this.veri.sunum.anadallar); }
  goster() {
    const sun = this.sunumVar() && this.mod === "sunum";
    this.panel.style.display = sun ? "" : "none";
    this.svg.style.display = sun ? "none" : "";
    this.modDugmesi.textContent = sun ? "Ağaç" : "Sunum";
    this.modDugmesi.style.display = this.sunumVar() ? "" : "none";
  }

  // ---- sunum görünümü ----
  secDal(kod) {
    this.secim = this.secim.dal === kod && !this.secim.alan ? { dal: "", alan: "" } : { dal: kod, alan: "" };
    this.sunumCiz();
  }
  iceri(dal, alan) {
    this.secim = { dal, alan };
    this.sunumCiz();
  }
  geri() {
    this.secim = this.secim.alan ? { dal: this.secim.dal, alan: "" } : { dal: "", alan: "" };
    this.sunumCiz();
  }

  maddeSatiri(m, ust) {
    const sat = h("div", "yh-agac-m", ust);
    h("span", "yh-agac-nokta yh-agac-d-" + (m.havuz ? "bekliyor" : m.durum), sat);
    h("span", "yh-agac-m-sade", sat, sadeMetin(m));
    sat.setAttribute("title", [m.kod, m.baslik].filter(Boolean).join(" · ")); // kod yalnız üzerine gelince
    sat.addEventListener("click", (o) => { o.stopPropagation(); this.notAcAd(this.notlar[m.kod]); });
    this.sunumGrubu.push({ e: sat, d: { id: m.id, kod: m.kod } });
    if (m.alt && m.alt.length) {
      const k = h("div", "yh-agac-alt", ust);
      for (const a of m.alt) this.maddeSatiri(a, k);
    }
  }

  kutular(maddeler, ust) {
    const k = h("div", "yh-agac-kutular", ust);
    const ekle = (m) => {
      const x = h("span", "yh-agac-kutu yh-agac-d-" + (m.havuz ? "bekliyor" : m.durum), k);
      x.setAttribute("title", [m.kod, sadeMetin(m)].filter(Boolean).join(" · "));
      this.sunumGrubu.push({ e: x, d: { id: m.id, kod: m.kod } });
      for (const a of m.alt || []) ekle(a);
    };
    for (const m of maddeler) ekle(m);
  }

  sunumCiz() {
    const p = this.panel;
    while (p.firstChild) p.removeChild(p.firstChild);
    this.sunumGrubu = [];
    const s = this.veri && this.veri.sunum;
    if (!s || !s.anadallar) return;
    const sec = this.secim;
    const ust = h("div", "yh-agac-ust", p);
    h("span", "yh-agac-proje", ust, s.proje.ad || "Proje");
    const cb = h("div", "yh-agac-cubuk yh-agac-genel", ust);
    h("div", "", cb).style.width = s.proje.yuzde + "%";
    h("span", "yh-agac-yuzde yh-agac-genel-yuzde", ust, `%${s.proje.yuzde} (${s.proje.biten}/${s.proje.toplam})`);
    if (s.simdi) {
      const t = h("div", "yh-agac-simdi-satir", p, "Buradasın: " + sadeMetin(s.simdi));
      t.setAttribute("title", s.simdi.kod);
    }
    const an = h("div", "yh-agac-anahtar", p);
    for (const [k, ad] of DURUM_AD) {
      const o = h("span", "yh-agac-anahtar-oge", an);
      h("span", "yh-agac-nokta yh-agac-d-" + k, o);
      h("span", "", o, ad);
    }
    const yol = h("div", "yh-agac-yol", p);
    for (const d of yolDuraklari(s)) {
      const x = h("div", "yh-agac-durak yh-agac-" + d.durum, yol);
      h("span", "yh-agac-durak-ad", x, `${d.ad} %${d.yuzde}`);
      if (d.durum === "simdi") h("span", "yh-agac-burada", x, "Buradasın");
    }
    if (sec.dal) h("button", "yh-agac-geri", p, "← Geri").addEventListener("click", () => this.geri());
    for (const dal of s.anadallar) {
      const secili = sec.dal === dal.kod;
      const hayalet = !!sec.dal && !secili;
      const serit = h("div", "yh-agac-serit" + (secili ? " yh-agac-secili" : "") + (hayalet ? " yh-agac-hayalet" : ""), p);
      serit.setAttribute("data-dal", dal.kod);
      if (hayalet) serit.style.opacity = "0.2";
      serit.addEventListener("click", () => this.secDal(dal.kod));
      const bas = h("div", "yh-agac-serit-baslik", serit);
      h("span", "yh-agac-serit-ad", bas, dal.ad);
      h("div", "yh-agac-cubuk", bas).appendChild(h("div")).style.width = dal.yuzde + "%";
      h("span", "yh-agac-yuzde yh-agac-dal-yuzde", bas, `%${dal.yuzde} (${dal.biten}/${dal.toplam})`);
      const alanlar = h("div", "yh-agac-alanlar", serit);
      for (const a of dal.alanlar) {
        for (const m of a.maddeler) this.notlar[m.kod] = a.not;
        if (sec.alan && !(secili && sec.alan === a.not)) continue; // içe inince yalnız o alan
        const kart = h("div", "yh-agac-alan" + (a.simdi ? " yh-agac-simdi" : ""), alanlar);
        kart.setAttribute("title", a.kod);
        h("div", "yh-agac-alan-ad", kart, `${a.ad} · %${a.yuzde}`);
        if (sec.alan) {
          for (const m of a.maddeler) this.maddeSatiri(m, kart);
        } else {
          this.kutular(a.maddeler, kart);
          kart.addEventListener("click", (o) => { o.stopPropagation(); this.iceri(dal.kod, a.not); });
        }
      }
    }
    this.canliBoya();
  }

  notAcAd(not) {
    if (not) this.app.workspace.openLinkText(String(not).replace(/[.]md$/, ""), "", false);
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
    const hepsi = [...(this.dugumGrubu || []), ...(this.sunumGrubu || [])];
    if (eski && !ayni) {
      for (const x of hepsi) if (this.canliMi(x.d, eski)) this.bitenler.add(x.d.id);
    }
    if (yeni) for (const x of hepsi) if (this.canliMi(x.d, yeni)) this.bitenler.delete(x.d.id);
    this.canli = yeni;
    this.canliBoya();
  }

  canliBoya() {
    for (const x of this.dugumGrubu || []) {
      x.d._c.classList.toggle("yh-agac-canli", this.canliMi(x.d, this.canli));
      x.d._c.classList.toggle("yh-agac-bitti", this.bitenler.has(x.d.id));
    }
    for (const x of this.sunumGrubu || []) {
      x.e.classList.toggle("yh-agac-canli", this.canliMi(x.d, this.canli));
      x.e.classList.toggle("yh-agac-bitti", this.bitenler.has(x.d.id));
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
    this.dalIste(this.eklenti.istenenDal);
    this.eklenti.istenenDal = "";
    this.sunumCiz();
    this.goster();
    await this.canliYukle();
  }

  // obsidian://yh-agac?dal=KOD: o ana dal seçili, sunum görünümü.
  dalIste(kod) {
    if (!kod || !this.sunumVar()) return;
    if (!this.veri.sunum.anadallar.some((d) => d.kod === kod)) return;
    this.secim = { dal: kod, alan: "" };
    this.mod = "sunum";
  }

  bos(mesaj) {
    this.veri = null;
    this.temizle();
    this.mesaj.textContent = mesaj;
    this.goster();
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
    // obsidian://yh-agac?vault=…&dal=KOD adresi görünümü açar (K-0067); dal isteğe bağlı.
    if (this.registerObsidianProtocolHandler) {
      this.registerObsidianProtocolHandler("yh-agac", (p) => this.ac((p && p.dal) || ""));
    }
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

  async ac(dal) {
    this.istenenDal = typeof dal === "string" ? dal : "";
    let leaf = this.app.workspace.getLeavesOfType(GORUNUM)[0];
    if (leaf && leaf.view && leaf.view.dalIste && this.istenenDal) {
      leaf.view.dalIste(this.istenenDal);
      this.istenenDal = "";
      leaf.view.sunumCiz();
      leaf.view.goster();
    }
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
