// @ts-check
// VS Code paneli: 'yh: Haritayı aç' (MOT-HRT-3a). harita.json ve kos_canli.json izlenir; değişince panel yenilenir.
// vscode parametre olarak verilebilir (sahte vscode ile node sınaması); yoksa gerçeği yüklenir.
"use strict";
// Tipler: node yerleşik modülleri editörün kendi tiplerinden; vscode tipi kurulmaz (npm bağımlılığı yok), any sayılır.
const fs = require("fs");
const path = require("path");

const DURUM = ["yol-haritasi", "_durum"];

/**
 * JSON dosyası okunur; yoksa ya da bozuksa null.
 * @param {string} yol
 * @returns {any}
 */
function jsonOku(yol) {
  try { return JSON.parse(fs.readFileSync(yol, "utf8")); } catch (e) { return null; }
}

// MOT-HRT-14: kurulu eklenti (~/.vscode/extensions/…) sayfa dosyalarını kendi içinde, motor yolunu kaynak.json'da taşır;
// depodan çalışınca (geliştirme, sınama) iki üst klasördeki harita/ ve motor/ kullanılır.
function ilkVar(adaylar) {
  const a = adaylar.filter(Boolean);
  return a.find((p) => fs.existsSync(p)) || a[a.length - 1];
}
const DEPO = path.join(__dirname, "..", "..");
const BILGI = jsonOku(path.join(__dirname, "kaynak.json")) || {};
const KAYNAK = ilkVar([path.join(__dirname, "harita"), path.join(DEPO, "harita")]);
const MOTOR = ilkVar([path.join(DEPO, "motor"), BILGI.motor, path.join(require("os").homedir(), ".yol-haritasi", "motor")]);

// MOT-HRT-18: kurulu eklenti depodaki panel dosyalarından eskiyse söyler. Özet vsix.py'deki ozet() ile aynı:
// "e/" eklenti + "h/" harita dosyaları, yola göre sıralı, sha256(yol \0 bayt \0).
function dosyalar(dir, onek, cikti) {
  let l = [];
  try { l = fs.readdirSync(dir, { withFileTypes: true }); } catch (e) { return cikti; }
  l.forEach((d) => {
    const y = path.join(dir, d.name);
    if (d.isDirectory()) dosyalar(y, onek + d.name + "/", cikti);
    else if (d.isFile()) cikti.push([onek + d.name, y]);
  });
  return cikti;
}
function ozet(eklentiDizin, haritaDizin) {
  const h = require("crypto").createHash("sha256");
  const tum = dosyalar(eklentiDizin, "e/", []).concat(dosyalar(haritaDizin, "h/", []));
  tum.sort((x, y) => (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0));
  tum.forEach(([ad, f]) => { h.update(Buffer.from(ad, "utf8")); h.update(Buffer.from([0])); h.update(fs.readFileSync(f)); h.update(Buffer.from([0])); });
  return h.digest("hex");
}
// Kurulu pakette kaynak.json'da ozet + depo vardır; depodaki özet farklıysa "eski". Depoya erişilemezse sessiz (null).
function eskiMi(bilgi) {
  if (!bilgi || !bilgi.ozet || !bilgi.depo) return null;
  const e = path.join(bilgi.depo, "eklenti", "yh-harita");
  if (!fs.existsSync(path.join(e, "package.json"))) return null;
  try { return ozet(e, path.join(bilgi.depo, "harita")) !== bilgi.ozet; } catch (x) { return null; }
}
function yenileKomutu(depo) {
  return ["-3.12", "-m", "yolharitasi", "--kok", depo, "kur", "--vsix", "--onay"];
}

function canliKod(kok, simdi) { // simdi: saniye (epoch); 10 dk güncellenmeyen kayıt bayat

  const c = jsonOku(path.join(kok, ...DURUM, "kos_canli.json"));
  if (!c || !c.madde) return "";
  const t = Number(c.guncelleme);
  if (t && simdi - t > 600) return "";
  return c.madde.kod || "";
}

// Canlı ajan (MOT-HRT-28c): kos_canli.json + CANLI.md -> kokpit bandı. harita.json yalnız durum değişince yenilenir;
// ajanın adımları buradan gelir. Sürücü pid'i yaşamıyorsa, madde kapandıysa ya da kayıt bayatsa canlı değil.
function pidYasiyor(pid) {
  if (!pid) return false;
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; }
}
const ADIM_RE = /^- (\d\d:\d\d:\d\d) \*\*([^*]+)\*\*(?: · (.*))?$/;
function duraklatilanlar(kok) {
  let l = [];
  try { l = fs.readdirSync(path.join(kok, ...DURUM, "duraklat")).filter((f) => f.endsWith(".json")).sort(); } catch (e) { return []; }
  const sonuc = [];
  l.forEach((f) => {
    const v = jsonOku(path.join(kok, ...DURUM, "duraklat", f));
    if (v && v.kod) sonuc.push({ id: String(v.id || ""), kod: String(v.kod) });
  });
  return sonuc;
}

// Zaman çizelgesi (MOT-HRT-50a, F-0064): olay adı -> sade metin; listede olmayan olay (iç kayıt) çizelgeye girmez.
const OLAY_ADI = {
  kos_sur_basla: "koşu başladı", basla: "işe başlandı", bitti: "iş bitti", bitti_reddi: "kapanış reddedildi",
  kos_deneme: "deneme kapanmadı", kos_birlestir: "ana dala birleştirildi", kos_commit: "commit atıldı", kos_bol: "iş bölündü",
  ekle: "yeni iş açıldı", iptal: "iş iptal edildi", soru: "sana soru soruldu", cevap: "soru cevaplandı", sorun: "sorun kaydedildi",
  sorun_kapandi: "sorun kapandı", kos_teshis: "takılma teşhis edildi", kos_askiya: "işler askıya alındı",
  kos_geri_birakildi: "iş geri bırakıldı", kos_limit_bekle: "limit bekleniyor", kos_tam_takim_basla: "tam test başladı",
  kos_tam_takim: "tam test", kos_sur_bitti: "koşu bitti",
};
const CIZELGE_BOY = 20;
function olayAdi(o) {
  if (o.olay === "kos_birlestir" && o.durum !== "birlesti") return "birleştirilemedi";
  if (o.olay === "kos_tam_takim") return "tam test: " + String(o.sonuc || "bitti");
  return OLAY_ADI[o.olay];
}
// Son 20 olay: {saat, ad, id, yuva}. yuva olayda yoksa maddenin bu koşuda son görüldüğü yuvadan gelir (0: bilinmiyor).
function cizelge(l) {
  const yuvasi = {};
  const sonuc = [];
  l.forEach((o) => {
    const id = String(o.id || "");
    const m = /yuva-(\d+)$/.exec(String(o.oturum || ""));
    const yuva = Number(o.yuva) || (m ? Number(m[1]) : 0);
    if (id && yuva) yuvasi[id] = yuva;
    if (!Object.prototype.hasOwnProperty.call(OLAY_ADI, o.olay)) return;
    const t = Date.parse(String(o.zaman || ""));
    sonuc.push({ saat: isNaN(t) ? "" : saatMetni(t / 1000), ad: olayAdi(o), id, yuva: yuva || yuvasi[id] || 0 });
  });
  return sonuc.slice(-CIZELGE_BOY);
}

// Koşu özeti (canlı bant sayaçları): olaylar.jsonl'de son `kos_sur_basla`dan bu yana biten iş, açılan iş, soru, sorun, tur;
// koşu bittiyse bitiş zamanı ve nedeni. Dosyanın yalnız son 2 MB'ı okunur; değişmediyse (boy + zaman) önbellekten döner.
let KOS_OZET = { anahtar: "", deger: null };
function kosOzeti(kok) {
  const y = path.join(kok, ...DURUM, "olaylar.jsonl");
  let st;
  try { st = fs.statSync(y); } catch (e) { return null; }
  const an = y + "|" + st.mtimeMs + "|" + st.size;
  if (KOS_OZET.anahtar === an) return KOS_OZET.deger;
  const boy = Math.min(st.size, 2 * 1024 * 1024);
  let metin = "";
  try {
    const fd = fs.openSync(y, "r");
    try { const b = Buffer.alloc(boy); fs.readSync(fd, b, 0, boy, st.size - boy); metin = b.toString("utf8"); } finally { fs.closeSync(fd); }
  } catch (e) { return null; }
  const sat = metin.split("\n");
  if (boy < st.size) sat.shift(); // kesilen ilk satır yarım
  const l = [];
  sat.forEach((s) => {
    if (!s.trim()) return;
    let o; try { o = JSON.parse(s); } catch (e) { return; }
    if (o && o.olay === "kos_sur_basla") l.length = 0;
    if (o && (l.length || o.olay === "kos_sur_basla")) l.push(o);
  });
  let d = null;
  if (l.length) {
    const say = (ad) => l.filter((o) => o.olay === ad).length;
    const son = l.filter((o) => o.olay === "kos_sur_bitti").pop();
    d = {
      baslangic: String(l[0].zaman || ""), kip: String(l[0].kip || ""),
      biten: l.filter((o) => o.olay === "bitti" && o.id).map((o) => String(o.id)),
      yeni: say("ekle"), soru: say("soru"), sorun: say("sorun"), tur: say("kos_sur_tur"),
      bitis: son ? String(son.zaman || "") : "", neden: son ? String(son.neden || "").replace(/^DUR\s+/, "") : "",
      olaylar: cizelge(l),
    };
  }
  KOS_OZET = { anahtar: an, deger: d };
  return d;
}

// Çok ajanlı canlı veri (MOT-HRT-49a, F-0064): yuva listesi, sürücü aşaması ve sağlık. Paralel kipte işçi adımları
// kos_canli.json "yuvalar"a yazılır (üst düzey madde.adim oradan beslenmez); tek madde kipinde liste tek ajandır.
const SESSIZ_ESIK = 600; // sn: bu kadar olaysız (ya da araç sonucu gelmeden) geçen ajan "takılmış olabilir"
function saatMetni(sn) {
  const d = new Date(Number(sn) * 1000);
  return Number(sn) ? [d.getHours(), d.getMinutes(), d.getSeconds()].map((x) => String(x).padStart(2, "0")).join(":") : "";
}
function asamaOzet(a) {
  if (!a || typeof a !== "object" || !a.metin) return null;
  return { ad: String(a.ad || ""), metin: String(a.metin), baslangic: Number(a.baslangic) || 0, bitis: Number(a.bitis) || 0 };
}
// pid: bilinmiyorsa 0 (pidYasiyor: null). Yuvada aşama varsa işçi dönmüş, iş sürücüdedir: sessizlik takılma sayılmaz.
function saglikOzet(son, pid, asama, simdi, yasiyor) {
  const sessiz = son ? Math.max(0, Math.floor(simdi - son)) : 0;
  const yasar = pid ? !!yasiyor(pid) : null;
  const durum = asama ? "iyi" : yasar === false ? "surec_yok" : sessiz >= SESSIZ_ESIK ? "sessiz" : "iyi";
  return { durum, sessiz, pid, pidYasiyor: yasar };
}
function ajanOzet(y, simdi, yasiyor) {
  const baslangic = Number(y.baslangic) || 0, aracZaman = Number(y.arac_zaman) || 0, aracBitti = Number(y.arac_bitti) || 0;
  const asama = asamaOzet(y.asama);
  return {
    yuva: Number(y.yuva) || 0,
    kod: String(y.kod || y.id || ""),
    baslik: String(y.baslik || ""),
    model: String(y.model || ""),
    efor: String(y.efor || ""),
    hesap: String(y.hesap || ""),
    makine: String(y.makine || ""),
    yer: String(y.yer || ""),
    baslangic,
    adim: Number(y.adim) || 0,
    arac: String(y.arac || ""),
    aracAyrinti: String(y.ayrinti || ""),
    aracZaman,
    aracBitti,
    adimlar: (Array.isArray(y.adimlar) ? y.adimlar : []).filter((a) => a && typeof a === "object")
      .map((a) => ({ saat: saatMetni(a.saat), zaman: Number(a.saat) || 0, arac: String(a.arac || ""), ayrinti: String(a.ayrinti || "") })),
    asama,
    saglik: saglikOzet(Math.max(baslangic, aracZaman, aracBitti), Number(y.pid) || 0, asama, simdi, yasiyor),
  };
}

// Motorun "ZATEN SÜRÜYOR" diye doğruladığı sürücü: bilgisayar uyuyup uyanınca kayıt bayat kalsa da bant canlı gösterir.
let dogrulananPid = 0;

// Koşuyu başlat sonucu düz dille. Koşu zaten açıksa neden ilerlemediği yazılır (`kos_canli.json` `bekliyor`).
function baslatMetni(kok, out) {
  const s = String(out || "").trim().split(/\r?\n/)[0];
  const z = /^ZATEN SÜRÜYOR pid (\d+)/.exec(s);
  if (!z) return /^DEVREDİLDİ/.test(s) ? "Koşu başladı" : s.slice(0, 200) || "Koşu başladı";
  if (/takılmış/.test(s)) return "Koşu takılmış, kapatılamadı; bilgisayarı yeniden başlatıp yine dene";
  dogrulananPid = Number(z[1]);
  const c = jsonOku(path.join(kok, ...DURUM, "kos_canli.json")) || {};
  const soru = /(\d+) soru bekliyor/.exec(String(c.bekliyor || ""));
  if (soru) return "Koşu zaten açık; " + soru[1] + " soruya cevap bekliyor";
  return "Koşu zaten açık" + (c.asama && c.asama.ad === "bosta" ? "; hazır iş yok, yeni iş gelince kendisi alır" : "");
}

function canliDurum(kok, simdi, yasiyor) {
  yasiyor = yasiyor || pidYasiyor;
  const c = jsonOku(path.join(kok, ...DURUM, "kos_canli.json")) || {};
  const s = c.surucu && typeof c.surucu === "object" ? c.surucu : null;
  const m = c.madde && typeof c.madde === "object" ? c.madde : null;
  const t = Number(c.guncelleme) || 0;
  const surucu = !!(s && yasiyor(Number(s.pid)));
  let asama = asamaOzet(c.asama);
  const tt = c.tam_takim && typeof c.tam_takim === "object" ? c.tam_takim : null; // arka plandaki tam test
  const tamTest = tt ? { ad: "tam_test", metin: "tam test koşuyor", baslangic: Number(tt.baslangic) || 0, bitis: 0 } : null;
  // sohbet içi madde (sürücüsüz) 10 dk sessizse bayat; bitişi ileride olan aşama (limit beklemesi) sessiz de olsa taze
  const taze = (t && simdi - t <= (s ? 3600 : 600)) || !!(surucu && ((asama && asama.bitis > simdi) || Number(s.pid) === dogrulananPid));
  // Sürücü süreci yaşıyorsa madde kapansa da koşu canlı: işçi kapanıştan sonra tam testi koşarken bant
  // "çalışmıyor" yazıp kişiye koşu durdu sandırıyordu.
  const canli = !!((m && !m.kapandi && taze && (s ? surucu : true)) || (surucu && taze));
  let md = "";
  try { md = fs.readFileSync(path.join(kok, ...DURUM, "CANLI.md"), "utf8"); } catch (e) { md = ""; }
  const sat = md.split(/\r?\n/);
  // MOT-BAS-158: kapanan koşunun notu "Son yürüyen"; canlı değilken "Şimdi yürüyen" kalmışsa da son yürüyen gösterilir
  const bas = /^# (?:Şimdi|Son) yürüyen: (\S+)/.exec(sat[0] || "");
  // MOT-KOS-114b: canlı değilken (kayıt yok / bayat) notun anlattığı "son yürüyen"; paralel notta bütün kodlar
  const son = /^# Son yürüyen: (.+?) — bitti (\d\d:\d\d:\d\d)(?: \((.*)\))?\s*$/.exec(sat[0] || "");
  const kalan = /^# Şimdi yürüyen: (.+?)\s*$/.exec(sat[0] || "");
  let sonYur = { kod: "", saat: "", neden: "" };
  if (!canli && son) sonYur = { kod: son[1], saat: son[2], neden: son[3] || "" };
  else if (!canli && kalan) sonYur = { kod: kalan[1], saat: "", neden: "koşu durdu (kayıt yok ya da bayat)" };
  const adimlar = [];
  sat.forEach((l) => { const x = ADIM_RE.exec(l); if (x) adimlar.push({ saat: x[1], arac: x[2], ayrinti: x[3] || "" }); });
  const yuvalar =c.yuvalar && typeof c.yuvalar === "object" ? Object.keys(c.yuvalar).map((k) => c.yuvalar[k])
    .filter((y) => y && typeof y === "object" && (y.kod || y.id)) : [];
  let ajanlar = [];
  if (canli && yuvalar.length) ajanlar = yuvalar.map((y) => ajanOzet(y, simdi, yasiyor)).sort((a, b) => a.yuva - b.yuva);
  else if (canli && m && !m.kapandi) {
    ajanlar = [ajanOzet(Object.assign({}, m, {
      baslik: m.baslik || (bas ? (sat[2] || "").trim() : ""), adim: m.adim != null ? m.adim : adimlar.length,
      arac: s && s.arac, ayrinti: s && s.ayrinti, arac_zaman: (s && s.arac_zaman) || t, arac_bitti: s && s.arac_bitti,
      adimlar: [], pid: 0,
    }), simdi, yasiyor)];
    ajanlar[0].adimlar = adimlar.slice(-8).map((a) => Object.assign({ zaman: 0 }, a));
    if (asama) { ajanlar[0].asama = asama; ajanlar[0].saglik.durum = "iyi"; }
  }
  if (!asama) asama = tamTest;
  // Genel sağlık: ajan varsa en kötüsü; ajan arasında sürücünün kendi sessizliği (aşaması yoksa)
  let saglik = null;
  if (canli) {
    const kotu = ajanlar.find((a) => a.saglik.durum === "surec_yok") || ajanlar.find((a) => a.saglik.durum === "sessiz");
    if (ajanlar.length) saglik = Object.assign({ kod: (kotu || ajanlar[0]).kod }, (kotu || ajanlar[0]).saglik);
    else saglik = Object.assign({ kod: "" }, saglikOzet(Math.max(t, Number(s && s.arac_zaman) || 0), Number(s && s.pid) || 0, asama, simdi, yasiyor));
  }
  const sonuc = {
    canli,
    surucu,
    kip: (s && s.kip) || "",
    kod: (m && m.kod) || (bas ? bas[1] : ""),
    sonKod: sonYur.kod, sonSaat: sonYur.saat, sonNeden: sonYur.neden,
    kapandi: !!(m && m.kapandi),
    baslik: bas ? (sat[2] || "").trim() : "",
    model: (m && m.model) || "",
    efor: (m && m.efor) || "",
    yer: (m && m.yer) || "",
    baslangic: (m && Number(m.baslangic)) || 0,
    adim: m && m.adim != null ? Number(m.adim) || 0 : adimlar.length,
    son: s && s.arac ? s.arac + (s.ayrinti ? " · " + s.ayrinti : "") : "",
    // Bekleme (test / uzun komut): araç başladı, sonucu henüz gelmedi; panel geçen süreyi canlı sayar
    arac: (s && s.arac) || "",
    aracAyrinti: (s && s.ayrinti) || "",
    aracZaman: (s && Number(s.arac_zaman)) || 0,
    aracBitti: (s && Number(s.arac_bitti)) || 0,
    adimlar: adimlar.slice(-8),
    guncelleme: t,
    durIstegi: fs.existsSync(path.join(kok, ...DURUM, "kos_dur_istegi")), // Durdur basıldı, madde bitince durur (MOT-HRT-31b)
    duraklatilan: duraklatilanlar(kok), // Duraklat basıldı: _durum/duraklat/<id>.json (MOT-HRT-37d)
    vekil: kisiVekil(), // bu makinede kişi vekili: kapalıysa bantta "Vekili aç"
    kosu: kosOzeti(kok), // bu koşunun (ya da son koşunun) sayaçları
    // Uzak yuvada (laptop) yürüyen işler: bant "laptopta: KOD" gösterir
    uzak: canli && c.yuvalar && typeof c.yuvalar === "object" ? Object.keys(c.yuvalar).map((k) => c.yuvalar[k])
      .filter((y) => y && typeof y === "object" && y.makine && y.kod).map((y) => ({ makine: String(y.makine), kod: String(y.kod), baslangic: Number(y.baslangic) || 0 })) : [],
    ajanlar,
    asama, // sürücünün ajan arası işi: {ad, metin, baslangic, bitis}; yoksa null
    tamTest,
    saglik,
  };
  // Paralel kip: tekil alanlar yuvalardan dolar ("0 adım" ve CANLI.md'nin "N ajan çalışıyor" satırı başlık olmasın)
  if (canli && yuvalar.length) {
    const ilk = ajanlar[0];
    const son = ajanlar.reduce((a, b) => (b.aracZaman > a.aracZaman ? b : a));
    Object.assign(sonuc, {
      kod: ilk.kod, kapandi: false, baslik: ilk.baslik, model: ilk.model, efor: ilk.efor, yer: ilk.yer, baslangic: ilk.baslangic,
      adim: ajanlar.reduce((n, a) => n + a.adim, 0),
      son: son.arac ? son.arac + (son.aracAyrinti ? " · " + son.aracAyrinti : "") : "",
      arac: son.arac, aracAyrinti: son.aracAyrinti, aracZaman: son.aracZaman, aracBitti: son.aracBitti,
      adimlar: [].concat(...ajanlar.map((a) => a.adimlar)).sort((a, b) => a.zaman - b.zaman).slice(-8)
        .map((a) => ({ saat: a.saat, arac: a.arac, ayrinti: a.ayrinti })),
    });
  }
  return sonuc;
}

function mdler(dir, cikti) {
  let l = [];
  try { l = fs.readdirSync(dir, { withFileTypes: true }); } catch (e) { return cikti; }
  l.forEach((d) => {
    const y = path.join(dir, d.name);
    if (d.isDirectory()) { if (d.name !== "_durum") mdler(y, cikti); } else if (d.name.endsWith(".md")) cikti.push(y);
  });
  return cikti;
}

// Not isteği (MOT-HRT-19a): panel yol ister, eklenti yalnız <kök>/yol-haritasi/ ve ek kasalar içindeki .md'yi okur.
// Yol doğrulama: göreli ya da mutlak; gerçek yol (symlink çözülür) izinli kökün içinde değilse null.
function notYolu(kok, istek, ekKasalar) {
  const r = String(istek || "");
  if (!r || r.indexOf("\0") >= 0 || !/\.md$/i.test(r)) return null;
  const kokler = [path.join(kok, "yol-haritasi")].concat((ekKasalar || []).map(String).filter(Boolean));
  const gercek = (x) => { try { return fs.realpathSync(x); } catch (e) { return null; } };
  // Göreli yol sırayla her kökte denenir (BEYİN notundaki [[bağ]] ek kasada çözülsün).
  let hedef = null;
  if (path.isAbsolute(r)) hedef = gercek(r);
  else for (const k of kokler) { hedef = gercek(path.join(k, r)); if (hedef) break; }
  if (!hedef) return null;
  for (const k of kokler) {
    const g = gercek(k);
    if (!g) continue;
    const rel = path.relative(g, hedef);
    if (rel && !rel.startsWith("..") && !path.isAbsolute(rel)) return hedef;
  }
  return null;
}

// Bağ çözücü (MOT-HRT-19b-1): [[ad]], [[ad#bölüm]], [[ad|takma]] (köşeli parantezli ya da çıplak) dosya adıyla not yoluna çözülür.
// Dönüş: {ad, bolum, takma, yol, cozuldu}; bulunamayan {cozuldu:false, yol:null}. Yol notYolu denetiminden geçer.
function bagCoz(kok, bag, ekKasalar) {
  let h = String(bag == null ? "" : bag).trim().replace(/^\[\[/, "").replace(/\]\]$/, "");
  let takma = "", bolum = "";
  const b = h.indexOf("|");
  if (b >= 0) { takma = h.slice(b + 1).trim(); h = h.slice(0, b); }
  const d = h.indexOf("#");
  if (d >= 0) { bolum = h.slice(d + 1).trim(); h = h.slice(0, d); }
  const ad = h.trim().replace(/\.md$/i, "");
  const sonuc = { ad: ad, bolum: bolum, takma: takma, yol: null, cozuldu: false };
  if (!ad) return sonuc;
  const kokler = [path.join(kok, "yol-haritasi")].concat((ekKasalar || []).map(String).filter(Boolean));
  const norm = (x) => x.replace(/\\/g, "/").toLowerCase();
  const hedef = norm(ad);
  let en = null;
  for (const k of kokler) {
    for (const f of mdler(k, [])) {
      const y = notYolu(kok, f, ekKasalar);
      if (!y) continue;
      const tam = norm(y.replace(/\.md$/i, ""));
      if (tam === hedef || tam.endsWith("/" + hedef)) { en = y; break; }
    }
    if (en) break;
  }
  if (en) { sonuc.yol = en; sonuc.cozuldu = true; }
  return sonuc;
}

// Kaynak dosya isteği (kanıttaki / koşu sonundaki dosya adı): yalnız depo kökü içindeki var olan dosya; .git içi,
// boş bayt ve kök dışına çıkan yol (.., symlink) reddedilir. Dönüş gerçek yol ya da null.
function dosyaYolu(kok, istek) {
  const r = String(istek || "").trim();
  if (!kok || !r || r.indexOf("\0") >= 0) return null;
  const gercek = (x) => { try { return fs.realpathSync(x); } catch (e) { return null; } };
  const k = gercek(kok);
  const h = gercek(path.isAbsolute(r) ? r : path.join(kok, r));
  if (!k || !h) return null;
  const rel = path.relative(k, h);
  if (!rel || rel.startsWith("..") || path.isAbsolute(rel)) return null;
  if (rel.split(/[\\/]/)[0] === ".git") return null;
  try { if (!fs.statSync(h).isFile()) return null; } catch (e) { return null; }
  return h;
}

// Tek üretim sırası: aynı anda gelen yenileme istekleri tek `yh uret`te birleşir; üretim sürerken gelen istek
// bitince bir kez daha çalıştırır (son durum kaçmaz). mesgul(): üretim sürüyor ya da bitişin üzerinden sogumaMs
// geçmedi (uret'in yazdığı notlar not izleyicisini yeniden tetiklemesin).
function uretSirasi(uret, sogumaMs, saat) {
  sogumaMs = sogumaMs == null ? 3000 : sogumaMs;
  saat = saat || Date.now;
  let calisiyor = false, bekleyen = false, bitis = 0;
  const bekleyenler = [];
  function kos() {
    calisiyor = true; bekleyen = false;
    const cb = bekleyenler.splice(0);
    uret(() => {
      calisiyor = false; bitis = saat();
      cb.forEach((f) => { try { f(); } catch (e) { /* çağıranın hatası sırayı bozmaz */ } });
      if (bekleyen) kos();
    });
  }
  return {
    iste(bitti) {
      if (typeof bitti === "function") bekleyenler.push(bitti);
      if (calisiyor) { bekleyen = true; return false; }
      kos();
      return true;
    },
    mesgul() { return calisiyor || saat() - bitis < sogumaMs; },
    sonBitis() { return bitis; },
  };
}

// Ön bilgi (--- ... ---) atılır; satır sonundaki ^kod çapası ve "anahtar:: değer" alanları sadeleşir
// (id/dependsOn/efor gibi makine alanları düşer, kalanı "anahtar: değer" olur).
const MAKINE_ALAN = /^(id|dependsOn|efor|onay|kaynak|oneri|secenek|tur|durum|sira)$/i;
function notSadelestir(metin) {
  let t = String(metin).replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
  t = t.replace(/^---\n[\s\S]*?\n---[ \t]*(\n|$)/, "");
  const cikti = [];
  t.split("\n").forEach((s) => {
    s = s.replace(/\s*\^[A-Za-z0-9-]+\s*$/, "").replace(/\s*\[(?:id|dependsOn)::[^\]]*\]/g, "");
    const m = /^(\s*(?:[-*]\s+)?)([^\s:\[\]]+):: ?(.*)$/.exec(s);
    if (m) {
      if (MAKINE_ALAN.test(m[2])) return;
      s = m[1] + m[2] + ": " + m[3];
    }
    cikti.push(s);
  });
  return cikti.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

// Geri bağlantılar (MOT-HRT-19c): hedef nota [[bağ]] veren notlar. Her dosyanın bağ listesi önbellekte tutulur;
// dosyanın değişim zamanı ya da boyu değişince o dosya yeniden okunur, silinen dosya önbellekten düşer.
function geriOnbellekYeni() { return { dosya: new Map(), okunan: 0 }; }
const GERI_ONBELLEK = geriOnbellekYeni();
function bagAdlari(ham) {
  const l = new Set();
  const re = /\[\[([^\[\]]+)\]\]/g;
  let m;
  while ((m = re.exec(ham))) {
    const ad = m[1].split("|")[0].split("#")[0].trim().replace(/\.md$/i, "").replace(/\\/g, "/").toLowerCase();
    if (ad) l.add(ad);
  }
  return Array.from(l);
}
function geriBaglar(kok, hedefYol, ekKasalar, onbellek) {
  const ob = onbellek || GERI_ONBELLEK;
  const hedef = notYolu(kok, hedefYol, ekKasalar);
  if (!hedef) return [];
  const tam = hedef.replace(/\\/g, "/").replace(/\.md$/i, "").toLowerCase();
  const kokler = [path.join(kok, "yol-haritasi")].concat((ekKasalar || []).map(String).filter(Boolean));
  const gorulen = new Set(), cikti = [];
  for (const k of kokler) {
    for (const f of mdler(k, [])) {
      const y = notYolu(kok, f, ekKasalar);
      if (!y || gorulen.has(y)) continue;
      gorulen.add(y);
      let st;
      try { st = fs.statSync(y); } catch (e) { continue; }
      let g = ob.dosya.get(y);
      if (!g || g.mtime !== st.mtimeMs || g.boy !== st.size) {
        let ham = "";
        try { if (st.size <= 2000000) ham = fs.readFileSync(y, "utf8"); } catch (e) { ham = ""; }
        g = { mtime: st.mtimeMs, boy: st.size, baglar: bagAdlari(ham) };
        ob.dosya.set(y, g);
        ob.okunan++;
      }
      if (y === hedef) continue;
      if (g.baglar.some((a) => tam === a || tam.endsWith("/" + a))) cikti.push({ yol: y, ad: path.basename(y, ".md") });
    }
  }
  for (const y of Array.from(ob.dosya.keys())) if (!gorulen.has(y)) ob.dosya.delete(y);
  cikti.sort((a, b) => a.ad.localeCompare(b.ad, "tr"));
  return cikti;
}

function notOku(kok, istek, ekKasalar) {
  const y = notYolu(kok, istek, ekKasalar);
  if (!y) return { ok: false, hata: "yol izinli değil" };
  let ham;
  try { ham = fs.readFileSync(y, "utf8"); } catch (e) { return { ok: false, hata: "okunamadı" }; }
  return { ok: true, yol: y, ad: path.basename(y, ".md"), md: notSadelestir(ham), geri: geriBaglar(kok, y, ekKasalar) };
}

// Not araması (MOT-HRT-20a): not adında ve gövdede arar (büyük/küçük harf yok sayılır); ad eşleşmesi önce; en çok 50 sonuç.
const ARA_SINIR = 50;
function notAra(kok, q, ekKasalar) {
  const a = String(q || "").trim().toLowerCase();
  if (a.length < 2) return { q: a, sonuc: [], kesildi: false };
  const kokler = [path.join(kok, "yol-haritasi")].concat((ekKasalar || []).map(String).filter(Boolean));
  const adli = [], govdeli = [];
  const gorulen = new Set();
  for (const k of kokler) {
    for (const f of mdler(k, [])) {
      const y = notYolu(kok, f, ekKasalar);
      if (!y || gorulen.has(y)) continue;
      gorulen.add(y);
      const ad = path.basename(y, ".md");
      if (ad.toLowerCase().indexOf(a) >= 0) { adli.push({ yol: y, ad: ad, ek: "" }); continue; }
      let ham;
      try { if (fs.statSync(y).size > 2000000) continue; ham = fs.readFileSync(y, "utf8"); } catch (e) { continue; }
      const i = ham.toLowerCase().indexOf(a);
      if (i >= 0) govdeli.push({ yol: y, ad: ad, ek: ham.slice(Math.max(0, i - 30), i + a.length + 50).replace(/\s+/g, " ").trim() });
    }
  }
  const hepsi = adli.concat(govdeli);
  return { q: a, sonuc: hepsi.slice(0, ARA_SINIR), kesildi: hepsi.length > ARA_SINIR };
}

// BEYİN sekmesi (MOT-HRT-22b): ek kasalardan birinde 00_INDEX.md varsa onun yolu; yoksa null. Yalnız okuma.
function beyinIndeks(kok, ekKasalar) {
  for (const k of (ekKasalar || []).map(String).filter(Boolean)) {
    const y = notYolu(kok, path.join(k, "00_INDEX.md"), ekKasalar);
    if (y) return y;
  }
  return null;
}

// Okuyucu isteği (MOT-HRT-19d): {tur, ref} karar / sorun / ders / madde notunu bulur; {yol} doğrudan not yolu. Hepsi notYolu denetiminden geçer.
function okuyucuYolu(kok, istek, ekKasalar) {
  const i = istek || {};
  if (i.yol) return notYolu(kok, i.yol, ekKasalar);
  const b = bul(kok, i.tur, i.ref);
  return b ? notYolu(kok, b.yol, ekKasalar) : null;
}

// Not yolu ve satır (0 tabanlı): madde ^kod çapasında, sorun / karar K-/S- ile başlayan dosyada, ders başlığı dosya adında.
function bul(kok, tur, ref) {
  const R = path.join(kok, "yol-haritasi");
  const r = String(ref || "");
  if (!r) return null;
  const tum = mdler(R, []);
  if (tur === "madde") {
    const an = "^" + r.toLowerCase();
    for (const f of tum) {
      const sat = fs.readFileSync(f, "utf8").split(/\r?\n/);
      const i = sat.findIndex((s) => s.trimEnd().endsWith(an));
      if (i >= 0) return { yol: f, satir: i };
    }
    return null;
  }
  const ad = (f) => path.basename(f, ".md");
  if (tur === "sorun" || tur === "karar") {
    const f = tum.find((x) => ad(x).startsWith(r + " ") || ad(x) === r);
    return f ? { yol: f, satir: 0 } : null;
  }
  if (tur === "ders") {
    const q = r.toLowerCase();
    const f = tum.find((x) => path.basename(path.dirname(x)) === "hafiza" && ad(x).toLowerCase() === q) ||
      tum.find((x) => path.basename(path.dirname(x)) === "hafiza" && ad(x).toLowerCase().startsWith(q.slice(0, 40)));
    return f ? { yol: f, satir: 0 } : null;
  }
  return null;
}

// Panelden cevap (MOT-HRT-3e): yh komutunun argümanları. Kapı onayı onay:: alanına "kişi <tarih> panelden: <söz>" yazar;
// soru cevabı yh cevap ile karar notu olur ("<cevap> (panelden, <tarih>)"). Kişinin sözü olduğu gibi gider.
function cevapKomutu(kok, c, bugun) {
  if (!c || !c.kod || !c.tur) return null;
  const soz = String(c.soz || "").trim();
  const yanit = String(c.yanit || "");
  const ret = yanit === "ret";
  const dugme = ret ? "ret" : yanit;
  const kayit = (soz ? soz : dugme) + " (panelden, " + bugun + ")";
  const taban = ["-3.12", "-m", "yolharitasi", "--kok", kok];
  if (c.tur === "kapi") {
    if (ret) return [...taban, "ayarla", c.kod, "not", "kişi reddetti " + bugun + " panelden: " + (soz || "ret"), "--neden", "panelden ret: " + (soz || "ret")];
    return [...taban, "ayarla", c.kod, "onay", "kişi " + bugun + " panelden: " + (soz || "onay"), "--neden", "panelden onay: " + (soz || "onay")];
  }
  if (c.tur === "onden") return [...taban, "cevap", c.kod, "--onden", (ret ? "ret: " : "") + kayit];
  if (c.tur === "soru") return [...taban, "cevap", c.kod, (ret ? "ret: " : "") + kayit];
  if (c.tur === "toplama") { // Toplama paneli (MOT-BAS-35a): kalem kararı yalnız kaydedilir, uygulamaz
    if (!/^[A-Za-z0-9._-]{1,64}$/.test(String(c.kod))) return null;
    return [...taban, "toplama", ret ? "ret" : "onay", c.kod, "--soz", soz];
  }
  return null;
}

// Canlı bantta Durdur (MOT-HRT-31b): `yh kos dur --kisi`; eldeki madde bitince durur, gece kipi de durur.
function durKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "dur", "--kisi"];
}

// Yenile (MOT-HRT-38): `yh uret`; harita.json yeniden yazılır, panel son hâli çizer.
function yenileUretKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "uret"];
}

// Otomatik yenile: yol-haritasi/ altında bir not değişince (Obsidian, editör, ajan) kısa bekleyip `yh uret` çalışır;
// harita.json yazılınca panel, kenar kokpit ve durum çubuğu kendiliğinden yenilenir. _durum/ izlenmez; uret'in kendi
// yazdığı notlar (SIMDI.md, Roadmap.md …) çalışırken ve hemen sonrasındaki soğumada yok sayılır: döngü kurulmaz.
function otoYenileci(uret, bekleMs, sogumaMs, saat) {
  bekleMs = bekleMs == null ? 1500 : bekleMs;
  sogumaMs = sogumaMs == null ? 3000 : sogumaMs;
  saat = saat || Date.now;
  let zaman = null, calisiyor = false, sus = 0;
  return function tetikle(yol) {
    if (/[\\/]_durum[\\/]/.test(String(yol || ""))) return false;
    if (calisiyor || saat() < sus) return false;
    if (zaman) clearTimeout(zaman);
    zaman = setTimeout(() => {
      zaman = null; calisiyor = true;
      uret(() => { calisiyor = false; sus = saat() + sogumaMs; });
    }, bekleMs);
    return true;
  };
}

// Koşu sonu dört düğme (MOT-HRT-34b, F-0026): commit | birlestir | push | depo. Ad ve aşama beyaz listeden geçer;
// kokpitten gelen başka hiçbir alan komuta girmez. Öneri salt okur; uygula yalnız kişi onay penceresinde "Onayla" derse.
const KOS_ISLEM = {
  commit: { etiket: "Commit et", soru: "Değişiklikler madde başına commit'lensin mi?", oneri: true },
  birlestir: { etiket: "Ana dala birleştir", soru: "Gece dalı ana dala birleştirilsin mi?", oneri: true },
  push: { etiket: "Push et", soru: "Ana dal uzak depoya gönderilsin mi? (zorla gönderme yok)", oneri: true },
  depo: { etiket: "Özel depo aç", soru: "GitHub'da gizli depo açılıp uzak bağlantı kurulsun mu?", oneri: false },
};

function kosIslemKomutu(kok, ad, asama) {
  const i = Object.prototype.hasOwnProperty.call(KOS_ISLEM, String(ad)) ? KOS_ISLEM[ad] : null;
  if (!i || !kok || (asama !== "oneri" && asama !== "uygula")) return null;
  const taban = ["-3.12", "-m", "yolharitasi", "--kok", kok];
  if (ad === "depo") return asama === "uygula" ? [...taban, "depo", "ac"] : null;
  return [...taban, ad, asama];
}

// Onay penceresi metni: başlık soru, ayrıntı önerinin çıktısı (uzunsa kırpılır).
function kosIslemOnay(ad, oneriCikti) {
  const i = KOS_ISLEM[ad];
  const ayr = String(oneriCikti || "").trim();
  return { metin: i.soru, ayrinti: ayr.length > 1500 ? ayr.slice(0, 1500) + "\n…" : ayr, dugme: i.etiket };
}

// Duraklat ve Devam et (MOT-HRT-37d): `yh duraklat KOD` / `yh devam KOD`; kod doğrulanır.
function duraklatKomutu(kok, c, devam) {
  const kod = String((c && c.kod) || "");
  if (!/^[A-Za-z0-9._-]+$/.test(kod)) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, devam ? "devam" : "duraklat", kod];
}

// Canlı bantta Vekili aç: `yh vekil ac` (kişi düzeyi `~/.yolharitasi/kisi.toml` `[vekil] acik = true`).
function vekilKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "vekil", "ac"];
}
// Bu makinede kişi vekili açık mı (motorun ayar.kisi_vekil'i gibi; `YH_EV` testlerde ev dizininin yerine geçer).
// true / false; dosya okunamazsa null (bant düğme göstermez).
function kisiVekil(ev) {
  const dizin = ev || process.env.YH_EV || path.join(require("os").homedir(), ".yolharitasi");
  let metin = "";
  try { metin = fs.readFileSync(path.join(dizin, "kisi.toml"), "utf8"); } catch (e) { return e && e.code === "ENOENT" ? false : null; }
  let bolum = "";
  for (const s of metin.replace(/^﻿/, "").split(/\r?\n/)) {
    const t = s.replace(/#.*$/, "").trim();
    const b = /^\[([^\]]+)\]$/.exec(t);
    if (b) { bolum = b[1].trim(); continue; }
    const d = /^acik\s*=\s*(true|false)$/.exec(t);
    if (bolum === "vekil" && d) return d[1] === "true";
  }
  return false;
}

// Claude'a sor (MOT-KOS-37e): düğme `yh iste <tür> <hedef>` çağırır; tür ve hedef doğrulanır.
function isteKomutu(kok, c) {
  if (!c || !["sorun", "soru", "hata"].includes(c.tur)) return null;
  const hedef = String(c.hedef || "").trim();
  if (!hedef || hedef.startsWith("-")) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "iste", c.tur, hedef];
}

// Ajan başlat: terminal yok, `/yh-kos` gibi. Düğme `yh ikinci KOD --kos --json` çağırır: motor denetler (red / uyarı),
// maddeyi sıranın en önüne alır ve sürücü yoksa `kos devret --kip gece` ile koşuyu başlatır; sürüyorsa ilk boş yuvada alınır.
// Uyarı varsa yalnız kişi onay kutusunu işaretlediyse `--onay` eklenir.
const IKINCI_KOD = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
function ikinciKomutu(kok, c) {
  if (!c || !IKINCI_KOD.test(String(c.kod || ""))) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "ikinci", String(c.kod), "--kos", ...(c.onay ? ["--onay"] : []), "--json"];
}
function ikinciKarar(c, cikti) {
  let r = null;
  try { r = JSON.parse(String(cikti || "").trim().split(/\r?\n/).pop()); } catch (e) { r = null; }
  if (!r || !Array.isArray(r.red) || !Array.isArray(r.uyari)) return { ok: false, red: ["denetim okunamadı"], uyari: [] };
  if (r.red.length) return { ok: false, red: r.red, uyari: r.uyari };
  if (r.cikis === 2 || (r.uyari.length && !(c && c.onay))) return { ok: false, red: [], uyari: r.uyari, onayGerek: true };
  if (r.cikis !== 0) return { ok: false, red: [String(r.metin || "başlatılamadı")], uyari: r.uyari };
  return { ok: true, red: [], uyari: r.uyari, metin: String(r.metin || "Koşu başladı"), surucu: String(r.surucu || "") };
}

// VS Code'da aç (madde): `yh plan KOD` maddenin plan notunu bulur, yoksa açar (planlar/KOD-….md); çıktı "var: yol" / "açıldı: yol".
function planKomutu(kok, kod) {
  if (!IKINCI_KOD.test(String(kod || ""))) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "plan", String(kod)];
}
function planYolu(cikti) {
  const m = /^(?:var|açıldı): (.+)$/m.exec(String(cikti || ""));
  return m ? { yol: m[1].trim(), yeni: m[0].startsWith("açıldı") } : null;
}

// Canlı bantta Laptopta başlat: ekip kipinde `yh kos uzak --makine AD --json` (K-0323); hedef makineye koşu isteği gönderir.
function uzakKomutu(kok, c) {
  const mk = String((c && c.makine) || "");
  if (mk && !/^[a-z0-9][a-z0-9_-]*$/.test(mk)) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "uzak", ...(mk ? ["--makine", mk] : []), "--json"];
}

// Canlı bantta Koşuyu başlat: `/yh-kos` ile aynı (`yh kos devret --kip gece`); sürücü varsa "ZATEN SÜRÜYOR" döner.
// Gece kipi: kişi bir sohbete yazınca koşu durmaz; yalnız Durdur (`kos dur --kisi`) durdurur (2026-12-08: kos kipi
// açılan sürücüler her istemde duruyordu, 29 duruşun 22'si buydu).
function kosBaslatKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "devret", "--kip", "gece"];
}

// Kokpit düğmeleri (MOT-HRT-13h): Sürdür ve İncele terminalde açılır. Sürdür komutu yazılır ama kişi Enter'a basar;
// İncele yalnız okuma yapan git komutudur. Komut metni doğrulanır; kabuk karakteri geçmez.
function eylemKomutu(c) {
  if (!c) return null;
  const komut = String(c.komut || "").trim();
  if (c.ad === "surdur") {
    if (!/^\/yh(?: [A-Za-z0-9._-]+)?$/.test(komut)) return null;
    return { metin: 'claude "' + komut + '"', calistir: false };
  }
  if (c.ad === "incele") {
    if (!/^yh\/gece-[A-Za-z0-9._-]+$/.test(komut)) return null;
    return { metin: "git log --stat main.." + komut, calistir: true };
  }
  return null;
}

// Hesap seçici (MOT-HRT-36c): dizin adı -> etiket (motorun kos._etiket'iyle aynı; kişi adı etikete girmez).
function hesapEtiketi(dizin) {
  const ad = path.basename(String(dizin || "").replace(/[\/]+$/, ""));
  return ad.indexOf("-") >= 0 ? ".claude-" + ad.slice(ad.lastIndexOf("-") + 1) : ad || ".claude";
}

// Hesap dizinleri: ayar (yh.hesaplar) doluysa o; yoksa ev dizinindeki .claude ve .claude-* (içinde .credentials.json olanlar).
function hesapListe(ev, ek) {
  let adaylar = Array.isArray(ek) ? ek.map(String).filter(Boolean) : [];
  if (!adaylar.length) {
    try {
      adaylar = fs.readdirSync(ev).filter((a) => a === ".claude" || a.startsWith(".claude-")).map((a) => path.join(ev, a));
    } catch (e) { adaylar = []; }
  }
  return adaylar.filter((d) => { try { return fs.statSync(path.join(d, ".credentials.json")).isFile(); } catch (e) { return false; } })
    .map((d) => ({ etiket: hesapEtiketi(d), dizin: d }));
}

// Hesap geçişi: kod ve hesap etiketi doğrulanır; ana hesap (.claude) için CLAUDE_CONFIG_DIR ayarlanmaz (boş = varsayılan).
// Dönüş: { ara: yh argümanları, env, metin } ya da null. Kişi Enter'a basar (calistir: false).
function hesapKomutu(kok, c, liste, ev) {
  if (!c || !/^[A-Za-z0-9._-]+$/.test(String(c.kod || ""))) return null;
  const h = (liste || []).find((x) => x.etiket === c.ad);
  if (!h) return null;
  const varsayilan = path.resolve(h.dizin) === path.resolve(path.join(ev || "", ".claude"));
  return {
    ara: ["-3.12", "-m", "yolharitasi", "--kok", kok, "ara", c.kod, "hesap geçişi: " + h.etiket + " hesabına geçildi", "--sirada", "/yh " + c.kod + " ile sür"],
    env: varsayilan ? { CLAUDE_CONFIG_DIR: null } : { CLAUDE_CONFIG_DIR: h.dizin },
    metin: 'claude "/yh ' + c.kod + '"',
  };
}

function bugunTarih(d) {
  const p = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
}

// Python başlatıcısı platforma göre (MOT-HRT-17): Windows'ta "py -3", Linux / Mac'te "python3".
// Komut kurucular sürüm bayrağını ("-3.12") başa koyar; burada başlatıcıya göre çevrilir.
// EKL-KUR-9b: sürüm durumunun tek kaynağı `yh surum --json` (surum.py); proje gerekmez, her klasörde çalışır.
const SURUM_ILK = 1500; // ms: açılışı bekletmemek için ilk bakış ertelenir
const SURUM_ARALIK = 6 * 60 * 60 * 1000; // uzak bakışı motor günde bire indirir
const SURUM_ADI = { depo: "depo", kullanici: "skill / komutlar", vsix: "VS Code paneli" };
function surumKomutu() {
  return ["-3.12", "-m", "yolharitasi", "surum", "--json"];
}
function guncelleKomutu() {
  return ["-3.12", "-m", "yolharitasi", "guncelle"];
}
// {eski, katmanlar: [{ad, ayrinti}] (yalnız eski olanlar)}; çıktı okunamazsa null.
function surumOzet(ham) {
  let d = null;
  try { d = JSON.parse(String(ham)); } catch (e) { return null; }
  if (!d || !d.katmanlar || typeof d.katmanlar !== "object") return null;
  const l = Object.keys(d.katmanlar).filter((a) => d.katmanlar[a] && d.katmanlar[a].durum === "eski")
    .map((a) => ({ ad: SURUM_ADI[a] || a, anahtar: a, ayrinti: String(d.katmanlar[a].ayrinti || "") }));
  // depo katmanı "origin/main: önde N · geride M": push edilmemiş commit sayısı (okunamazsa null)
  const o = /önde (\d+)/.exec(String((d.katmanlar.depo && d.katmanlar.depo.ayrinti) || ""));
  return { eski: !!d.eski, katmanlar: l, onde: o ? Number(o[1]) : null };
}
// Otomatik güncelleme kararı: yh eski, bütün commit'ler push edilmiş (önde 0) ve depo çekimi koşuyu bölmeyecekse
// `yh guncelle` kişi düğmeye basmadan çalışır. Yerel kod değişikliğini `yh guncelle` kendisi reddeder.
function otoGuncelleKarar(s, kosuyor) {
  if (!s || !s.eski) return { yap: false, neden: "" };
  if (s.onde == null) return { yap: false, neden: "push durumu okunamadı" };
  if (s.onde > 0) return { yap: false, neden: "push edilmemiş " + s.onde + " commit var; push edilince kendisi güncellenir" };
  if (kosuyor && s.katmanlar.some((k) => k.anahtar === "depo")) return { yap: false, neden: "koşu sürüyor; depo çekimi koşu bitince yapılır" };
  return { yap: true, neden: "" };
}
function surumMetni(s) {
  return s.katmanlar.map((k) => k.ad + ": " + k.ayrinti).join("\n");
}
function kenarSurum(s) {
  if (!s || !s.eski) return "";
  return '<h4 class="uyari">⚠ yh eski</h4><ul>' + s.katmanlar.map((k) => "<li><b>" + kacis(k.ad) + '</b> <span class="sade">' + kacis(k.ayrinti) + "</span></li>").join("") +
    '</ul><div class="pdug"><button class="pr" data-komut="guncelle">Güncelle</button></div>';
}

// Komut hatası tek satır: motorun stderr'deki son anlamlı satırı (Python izinin sonundaki "YhHata: …" dahil),
// yoksa stdout'un son satırı, o da yoksa hata iletisi. Panel ve bildirim aynı metni gösterir.
function komutHatasi(err, out, errout) {
  const son = (x) => String(x || "").trim().split(/\r?\n/).map((s) => s.trim()).filter(Boolean).pop() || "";
  return (son(errout) || son(out) || String((err && err.message) || "bilinmeyen hata")).slice(0, 200);
}

function pyBaslat(platform, args) {
  const a = Array.isArray(args) ? args.slice() : [];
  if (a.length && /^-3(\.\d+)?$/.test(a[0])) a.shift();
  if (platform === "win32") return { komut: "py", args: ["-3"].concat(a) };
  return { komut: "python3", args: a };
}

/**
 * yh komutu çalıştırılır (60 sn sınır).
 * @param {string} kok depo kökü (cwd)
 * @param {string[]} args
 * @param {(err: Error | null, out: string, errout: string) => void} cb
 * @param {string} [platform] sınama için; yoksa process.platform
 * @param {{sure?: number, env?: Object<string, string>}} [secenek] sure: ms sınırı (varsayılan 60 sn; commit / push /
 *   birleştir uzun sürebilir); env: ek ortam değişkenleri
 */
function yhCalistir(kok, args, cb, platform, secenek) {
  const env = Object.assign({}, process.env, { PYTHONPATH: MOTOR, PYTHONIOENCODING: "utf-8" }, (secenek && secenek.env) || {});
  const b = pyBaslat(platform || process.platform, args);
  const sure = (secenek && Number(secenek.sure)) || 60000;
  require("child_process").execFile(b.komut, b.args, { cwd: kok, env, encoding: "utf8", timeout: sure, maxBuffer: 16 * 1024 * 1024 },
    (err, out, errout) => {
      if (err && /** @type {any} */ (err).killed && !errout) errout = "süre sınırı (" + Math.round(sure / 1000) + " sn) aşıldı";
      cb(err, out, errout);
    });
}
const UZUN_SURE = 10 * 60 * 1000; // koşu sonu düğmeleri (MOT-HRT-34b): commit / birleştir / push / depo

/** @returns {string} 16 bayt rastgele, base64 */
function nonceUret() {
  return require("crypto").randomBytes(16).toString("base64");
}

// CSP (MOT-HRT-11): hiçbir şey varsayılan açık değil; betik yalnız nonce; stil <style nonce> ve cspSource;
// satır içi style="" yalnız veriden gelen genişlik/renk için (style-src-attr); görsel/yazı tipi cspSource.
/**
 * @param {string} nonce
 * @param {string} [cspSource] webview.cspSource
 * @returns {string} Content-Security-Policy değeri
 */
function csp(nonce, cspSource) {
  const k = cspSource || "";
  return ["default-src 'none'",
    "script-src 'nonce-" + nonce + "'",
    "style-src " + k + " 'nonce-" + nonce + "'",
    "style-src-attr 'unsafe-inline'",
    "img-src " + k + " data:",
    "font-src " + k].join("; ");
}

// dockview (EKO-KPT-2a): kütüphane stilini <style> öğesiyle kendi ekler; yüklenirken o öğeye nonce verilir (CSP).
function dockBetikleri(ayar) {
  if (!ayar || !ayar.dockUri || !ayar.dockPanelUri) return "";
  const n = ' nonce="' + ayar.nonce + '"';
  return "<script" + n + ">(function(){var o=document.createElement.bind(document);document.createElement=function(a,b){var e=o(a,b);" +
    "if(String(a).toLowerCase()==='style')e.setAttribute('nonce','" + ayar.nonce + "');return e;};})();</script>" +
    "<script" + n + ' src="' + ayar.dockUri + '"></script>' +
    // MOT-HRT-55: Ekosistem Haritası çizimi (cytoscape) de yüklenir; yoksa grafik "kütüphane yüklü değil" der
    (ayar.grafUri ? "<script" + n + ' src="' + ayar.grafUri + '"></script>' : "") +
    "<script" + n + ">delete document.createElement;</script>" +
    "<script" + n + ' src="' + ayar.dockPanelUri + '"></script>';
}

// ayar: {nonce, cspSource, kokpitUri, dockUri, dockPanelUri, grafUri}; yoksa (sınama / eski çağrı) betik gömülür, CSP yazılmaz.
/**
 * @param {any} veri harita.json içeriği
 * @param {{nonce?: string, cspSource?: string, kokpitUri?: string, dockUri?: string, dockPanelUri?: string, grafUri?: string}} [ayar]
 * @returns {string} panel HTML'i
 */
function sayfa(veri, ayar) {
  let html = fs.readFileSync(path.join(KAYNAK, "harita.html"), "utf8");
  const j = JSON.stringify(veri).replace(/<\//g, "<\\/").split(String.fromCharCode(0x2028)).join("\\" + "u2028").split(String.fromCharCode(0x2029)).join("\\" + "u2029");
  const n = ayar && ayar.nonce ? ' nonce="' + ayar.nonce + '"' : "";
  let betik;
  if (ayar && ayar.kokpitUri) betik = "<script" + n + ' src="' + ayar.kokpitUri + '"></script>';
  else {
    const js = fs.readFileSync(path.join(KAYNAK, "kokpit.js"), "utf8").replace(/<\/script/g, "<\\/script");
    betik = "<script" + n + ">\n" + js + "\n</script>";
  }
  const gomulu = '<script id="veri" type="application/json">' + j + "</script>\n" + betik + dockBetikleri(ayar);
  const bolum = motorBolumu(veri && veri.motorlar);
  if (bolum) html = html.replace('<div id="cekmece"></div>', (c) => '<div id="motorlar">' + bolum + "</div>" + MOTOR_DINLE + c);
  html = html.replace('<script src="kokpit.js"></script>', () => gomulu);
  if (ayar && ayar.nonce) {
    html = html.replace(/<style>/g, () => "<style" + n + ">").replace(/<script>/g, () => "<script" + n + ">");
    html = html.replace('<meta charset="utf-8">', () =>
      '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' + csp(ayar.nonce, ayar.cspSource) + '">');
  }
  return html;
}

// Durum çubuğu metni (MOT-HRT-3c): yüzde ve şu anki madde; canlı koşu varsa o, yoksa panodaki 'simdi'.
function durumMetni(veri, canli) {
  const p = (veri && veri.pano) || {};
  const y = p.bitis && p.bitis.yuzde != null ? p.bitis.yuzde : null;
  const kod = canli || (p.simdi && p.simdi.kod) || "";
  const parca = ["yh"];
  if (y !== null) parca.push("%" + y);
  if (kod) parca.push(kod);
  return parca.join(" · ");
}

// Son bakış (MOT-HRT-3f): durum = {zaman, biten:[kod], sorun:[id], ders:[ad]}; veriden anlık görüntü ve öncekiyle fark.
function anlik(veri, zaman) {
  const v = veri || {}, s = v.sorunlar || {};
  const biten = [];
  (v.zaman || []).forEach((g) => (g.biten || []).forEach((m) => { if (biten.indexOf(m.kod) < 0) biten.push(m.kod); }));
  return {
    zaman: zaman || "",
    biten,
    sorun: (s.acik || []).map((x) => x.id),
    ders: (s.dersler || []).map((d) => d.ad),
  };
}

function sonBakisFark(veri, onceki) {
  if (!onceki) return null;
  const v = veri || {}, s = v.sorunlar || {};
  const baslik = {};
  (v.zaman || []).forEach((g) => (g.biten || []).forEach((m) => { baslik[m.kod] = m.baslik; }));
  const a = anlik(veri, "");
  return {
    zaman: onceki.zaman || "",
    biten: a.biten.filter((k) => (onceki.biten || []).indexOf(k) < 0).map((k) => ({ kod: k, baslik: baslik[k] || "" })),
    sorun: (s.acik || []).filter((x) => (onceki.sorun || []).indexOf(x.id) < 0).map((x) => ({ id: x.id, baslik: x.baslik })),
    ders: (s.dersler || []).filter((d) => (onceki.ders || []).indexOf(d.ad) < 0).map((d) => ({ baslik: d.baslik })),
  };
}

// Sürücü durunca bildirim: "N iş bitti, M iş seni bekliyor"; N koşu başındaki görüntüye göre.
function bildirimMetni(veri, koşuBasi) {
  const f = sonBakisFark(veri, koşuBasi);
  const n = f ? f.biten.length : 0;
  const m = (((veri || {}).pano || {}).kisiden || {}).sayi || 0;
  return "yh: " + n + " iş bitti, " + m + " iş seni bekliyor";
}

// Kenar görünümü (MOT-HRT-9): etkinlik çubuğundaki yh simgesi; kısa kokpit. Metin kaçışlanır, betik yalnız nonce'lı.
/**
 * HTML kaçışı: & < > " karakterleri varlığa çevrilir.
 * @param {unknown} t
 * @returns {string}
 */
function kacis(t) {
  return String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// Kenar kokpitinin canlı bölümü (MOT-HRT-28e): çalışan ajanın işi, süresi, adım sayısı, son 5 adımı; koşu durunca son çıkış.
function sureMetni(sn) {
  sn = Math.max(0, Math.floor(Number(sn) || 0));
  const d = Math.floor(sn / 60);
  return d >= 60 ? Math.floor(d / 60) + " sa " + (d % 60) + " dk" : d ? d + " dk " + (sn % 60) + " sn" : sn + " sn";
}
// Çok ajanlı kenar (MOT-HRT-49b): her ajan ayrı blok, ajan arasında sürücü aşaması, sessizlikte takılma uyarısı.
function kenarTakilma(sag, son, asama, simdi) {
  sag = sag || {};
  const sn = Math.max(Number(sag.sessiz) || 0, son ? Math.floor(simdi - son) : 0);
  const yok = sag.durum === "surec_yok";
  if (asama || (!yok && sag.durum !== "sessiz" && sn < SESSIZ_ESIK)) return "";
  const surec = yok || sag.pidYasiyor === false ? "süreç yaşamıyor" : sag.pidYasiyor ? "süreç yaşıyor" : "süreç durumu bilinmiyor";
  return '<div class="uyari" role="alert">⚠ Takılmış olabilir: ' + (sn >= 60 ? Math.floor(sn / 60) + " dk sessiz · " : "") + surec + "</div>";
}
function kenarAsama(a, simdi) {
  if (!a || !a.metin) return "";
  return "<div><b>Sürücü:</b> " + kacis(a.metin) + (a.baslangic ? " · " + sureMetni(simdi - a.baslangic) : "") + "</div>";
}
function kenarAdimlar(adimlar) {
  const l = (adimlar || []).slice(-5).reverse().map((a) => "<li><code>" + kacis(a.saat) + "</code> <b>" + kacis(a.arac) + "</b>" + (a.ayrinti ? " " + kacis(a.ayrinti) : "") + "</li>").join("");
  return l ? '<ol class="adim">' + l + "</ol>" : "";
}
function kenarAjan(a, simdi, genel) {
  const ilkOncesi = !a.adim && !a.arac && !(a.adimlar || []).length;
  const asama = a.asama || null;
  const bilgi = [a.model ? "ajan " + a.model + (a.efor ? " · " + a.efor : "") : "", a.hesap ? "hesap " + a.hesap : "", a.makine || "",
    a.baslangic ? "başladı " + saatMetni(a.baslangic).slice(0, 5) + " (" + sureMetni(simdi - a.baslangic) + ")" : "",
    ilkOncesi ? "" : (a.adim || 0) + " adım"].filter(Boolean).join(" · ");
  const son = a.arac ? "<div>son: <b>" + kacis(a.arac) + "</b>" + (a.aracAyrinti ? " " + kacis(a.aracAyrinti) : "") +
    (a.aracZaman ? " · " + sureMetni(simdi - a.aracZaman) + " önce" : "") + "</div>" : "";
  const bekle = ilkOncesi ? '<div class="sade">Adım bekleniyor… ' + kacis(asama ? asama.metin : "ajan başlatıldı, ilk araç henüz gelmedi") + "</div>" : "";
  const ayniAsama = asama && genel && asama.metin === genel.metin;
  return '<div class="ajan"><div class="canli"><span class="nabiz"></span><b>' + kacis(a.kod) + "</b> " + kacis(a.baslik || "") + '</div><div class="sade">' + kacis(bilgi) + "</div>" +
    (ilkOncesi || ayniAsama ? "" : kenarAsama(asama, simdi)) + son +
    kenarTakilma(a.saglik, Math.max(a.baslangic || 0, a.aracZaman || 0, a.aracBitti || 0), asama, simdi) +
    (kenarAdimlar(a.adimlar) || bekle) + "</div>";
}
function kenarCanli(c, su, simdi) {
  if (c && c.canli && Array.isArray(c.ajanlar) && (c.ajanlar.length || !c.kapandi)) {
    const bit = c.kosu && Array.isArray(c.kosu.biten) ? c.kosu.biten.length : 0;
    const ust = "<div><b>" + (c.ajanlar.length ? c.ajanlar.length + " ajan çalışıyor" : "Ajan arası") + "</b>" + (bit ? ' <span class="sade">· bu koşuda ' + bit + " iş bitti</span>" : "") + "</div>";
    if (c.ajanlar.length) return ust + kenarAsama(c.asama, simdi) + c.ajanlar.map((a) => kenarAjan(a, simdi, c.asama)).join("");
    return ust + (kenarAsama(c.asama, simdi) || '<div class="sade">Sürücü sıradaki işe hazırlanıyor.</div>') +
      kenarTakilma(c.saglik, Math.max(Number(c.guncelleme) || 0, Number(c.aracZaman) || 0), c.asama, simdi);
  }
  if (c && c.canli) {
    const bit = c.kosu && Array.isArray(c.kosu.biten) ? c.kosu.biten.length : 0;
    const bilgi = [c.model ? "ajan " + c.model : "", c.baslangic ? sureMetni(simdi - c.baslangic) : "", (c.adim || 0) + " adım", bit ? "bu koşuda " + bit + " iş bitti" : ""].filter(Boolean).join(" · ");
    return '<div class="canli"><span class="nabiz"></span><b>' + kacis(c.kod) + "</b> " + kacis(c.baslik || "") + '</div><div class="sade">' + kacis(bilgi) + "</div>" +
      (kenarAdimlar(c.adimlar) || (c.kapandi ? '<div class="sade">İş kapandı, ajan son denetimi yapıyor.</div>' : '<div class="sade">Adım bekleniyor…</div>'));
  }
  const sc = (su && su.son_cikis) || null;
  const neden = sc ? String(sc.neden || "").replace(/^DUR\s+/, "") : "";
  const sonY = c && c.sonKod ? '<div class="sade">Son yürüyen: ' + kacis(c.sonKod) + (c.sonSaat ? " — bitti " + kacis(c.sonSaat.slice(0, 5)) : "") +
    (c.sonNeden ? " (" + kacis(String(c.sonNeden).replace(/^DUR\s+/, "")) + ")" : "") + "</div>" : "";
  return "<div>Koşu çalışmıyor</div>" + sonY + (neden ?'<div class="sade">Son çıkış' + (sc.zaman ? " " + kacis(String(sc.zaman).slice(11, 16)) : "") + ": " + kacis(neden) + "</div>" : "");
}

// Çok proje (MOT-PRJ-4a, F-0062): sürücü ayarında [[motor]] varsa kenar panel bağlı projeleri listeler.
// Veri `yh proje liste --json`; motorun haritası salt okunur yüklenir, hiçbir projeye yazılmaz.
function projeKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "proje", "liste", "--json"];
}

/** Ayar dosyasında [[motor]] bölümü var mı (yoksa komut hiç çalışmaz: tek projeli kişide bedel yok). */
function motorVar(kok) {
  try { return /^\s*\[\[\s*motor\s*\]\]/m.test(fs.readFileSync(path.join(kok, ".yolharitasi.toml"), "utf8")); }
  catch (e) { return false; }
}

/** `proje liste --json` çıktısı → dizi; bozuksa null (eski liste korunur). */
function projeOzet(ham) {
  try {
    const l = JSON.parse(String(ham || ""));
    return Array.isArray(l) ? l.filter((d) => d && typeof d === "object" && d.ad) : null;
  } catch (e) { return null; }
}

// O projede aç ve Koş (MOT-PRJ-4b): görünüm yalnız proje adını yollar; kök son `proje liste` sonucundan alınır.
// Koş yalnız yh kurulu hedefte ve kişi onay penceresinde "Koş" derse başlar.
function projeIslemi(m, liste) {
  if (!m || (m.komut !== "projeac" && m.komut !== "projekos") || !Array.isArray(liste)) return null;
  const d = liste.find((x) => x.ad === m.ad);
  if (!d || !d.kok) return null;
  const kos = m.komut === "projekos";
  if (kos && !d.kurulu) return null;
  return { is: kos ? "kos" : "ac", ad: String(d.ad), kok: String(d.kok) };
}

function projeDugmeleri(d) {
  if (!d.kok || d.hata === "klasör yok") return "";
  const b = (komut, yazi, ipucu) => '<button class="ikincil pr" data-komut="' + komut + '" data-ad="' + kacis(d.ad) + '" title="' + ipucu + '">' + yazi + "</button>";
  return '<div class="pdug">' + b("projeac", "O projede aç", "Projeyi yeni VS Code penceresinde açar") +
    (d.kurulu ? b("projekos", "Koş", "O projenin haritasında koşuyu başlatır (onay sorulur)") : "") + "</div>";
}

function kenarProjeler(liste) {
  if (!Array.isArray(liste) || !liste.length) return "";
  const li = liste.map((d) => {
    const ad = "<b>" + kacis(d.ad) + "</b>";
    if (!d.kurulu) return '<li class="proje" title="' + kacis(d.kok || "") + '">' + ad + ' <span class="sade">' + kacis(d.hata || "yh kurulu değil") + "</span>" + projeDugmeleri(d) + "</li>";
    const y = Math.max(0, Math.min(100, Number(d.yuzde) || 0));
    const ek = [d.imlec ? "sıradaki " + kacis(d.imlec) + (d.imlec_baslik ? " " + kacis(d.imlec_baslik) : "") : "sırada iş yok",
      (d.yarim || []).length ? (d.yarim || []).length + " yarım" : "",
      d.soru ? d.soru + " soru" : ""].filter(Boolean).join(" · ");
    return '<li class="proje" title="' + kacis(d.kok || "") + '">' + ad + " %" + y + '<div class="iz"><div class="cubuk" style="width:' + y + '%"></div></div>' +
      '<div class="sade">' + ek + "</div>" + projeDugmeleri(d) + "</li>";
  }).join("");
  return '<h4>Bağlı projeler</h4><ul class="projeler">' + li + "</ul>";
}

// Harita paneli Motorlar bölümü (MOT-PRJ-8): harita.json `motorlar` alanı, salt okunur; motor yoksa boş.
// Dosya yedeğinde (Harita.html) aynı bölümü harita_sayfa.motorlar_html çizer.
function motorBolumu(ozet) {
  if (!Array.isArray(ozet) || !ozet.length) return "";
  const li = ozet.map((d) => {
    const ad = "<b>" + kacis(d.ad) + "</b>";
    if (!d.kurulu) return "<li>" + ad + ' <span class="sade">' + kacis(d.hata || "yh kurulu değil") + "</span></li>";
    const y = Math.max(0, Math.min(100, Math.trunc(Number(d.yuzde) || 0)));
    const ek = [d.imlec ? ("sıradaki " + d.imlec + " " + (d.imlec_baslik || "")).trimEnd() : "sırada iş yok",
      (d.yarim || []).length ? d.yarim.length + " yarım" : "",
      d.soru ? d.soru + " soru" : ""].filter(Boolean).join(" · ");
    return "<li>" + ad + " %" + y + ' <progress max="100" value="' + y + '"></progress><div class="sade">' + kacis(ek) + "</div></li>";
  }).join("");
  return '<div class="kutu"><h3>Motorlar</h3><ul>' + li + "</ul></div>";
}

// Panelde bölüm, kokpitten ayrı kapta durur; yeni veriyle birlikte gelen `motorbolum` iletisiyle yenilenir.
const MOTOR_DINLE = "<script>window.addEventListener('message',function(e){var d=e.data||{},m=document.getElementById('motorlar');" +
  "if(m&&typeof d.motorbolum==='string'&&m.innerHTML!==d.motorbolum)m.innerHTML=d.motorbolum;});</script>";

// Senden beklenen (kenar): sayı değil, beklenen şeyin kendisi yazılır; tık haritada o işi açar. Sığmayan sayıyla anılır.
const BEKLENEN_EN_COK = 5;
function kenarBeklenen(kisiden) {
  const k = kisiden || {};
  const hepsi = (k.sorular || []).map((m) => ({ kod: m.kod, metin: m.soru || m.sade || m.baslik }))
    .concat((k.kapilar || []).map((m) => ({ kod: m.kod, metin: "Onayın gerekiyor: " + (m.sade || m.baslik) })));
  const sayi = Math.max(Number(k.sayi) || 0, hepsi.length);
  if (!sayi) return "<div>Seni bekleyen yok</div>";
  if (!hepsi.length) return "<div>" + sayi + " iş seni bekliyor</div>"; // eski veri: liste yok, yalnız sayı
  const gorunen = hepsi.slice(0, BEKLENEN_EN_COK);
  const kalan = sayi - gorunen.length;
  return '<ul class="beklenen">' + gorunen.map((m) => '<li><a href="#" class="git" data-kod="' + kacis(m.kod) + '" title="Haritada aç: ' + kacis(m.kod) + '">' +
    kacis(m.metin) + "</a></li>").join("") + "</ul>" + (kalan > 0 ? '<div class="sade">+' + kalan + " tane daha (haritada)</div>" : "");
}

// Kenar gövdesi: ilk açılışta sayfayla, sonra {govde} iletisiyle gider (sayfa yeniden yüklenmez: tık kaybolmaz, kaydırma kalır).
function kenarGovde(veri, canli, projeler, surum) {
  const p = (veri && veri.pano) || {};
  const y = Number(p.bitis && p.bitis.yuzde != null ? p.bitis.yuzde : 0) || 0;
  const simdi = p.simdi || {};
  const sade = simdi.sade || simdi.baslik || "";
  const sira = (p.siradaki || []).slice(0, 3);
  // Tık: harita açılır, o işin tanımı Ayrıntı panelinde gösterilir
  const bag = (kod, ic) => '<a href="#" class="git" data-kod="' + kacis(kod) + '" title="Haritada aç: ' + kacis(kod) + '">' + ic + "</a>";
  const li = sira.map((m) => "<li>" + bag(m.kod, "<b>" + kacis(m.kod) + "</b> " + kacis(m.sade || m.baslik)) + "</li>").join("") || "<li>Sırada iş yok</li>";
  return kenarSurum(surum) + "<div><b>%" + y + '</b> tamam</div><div class="iz"><div class="cubuk" style="width:' + y + '%"></div></div>' +
    "<h4>Çalışan ajan</h4>" + kenarCanli(canli, p.surucu, Date.now() / 1000) +
    "<h4>Şu anki iş</h4><div>" + (sade ? bag("burada", kacis(sade)) : "Şu an iş yok") + "</div>" +
    "<h4>Senden beklenen</h4>" + kenarBeklenen(p.kisiden) +
    "<h4>Sıradaki 3 iş</h4><ul>" + li + "</ul>" + kenarProjeler(projeler);
}

function kenarSayfa(veri, ayar, canli, projeler, surum) {
  const nonce = (ayar && ayar.nonce) || "";
  const n = nonce ? ' nonce="' + nonce + '"' : "";
  const kuralCsp = nonce ? '<meta http-equiv="Content-Security-Policy" content="' + csp(nonce, ayar.cspSource) + '">' : "";
  return '<!doctype html><html lang="tr"><head><meta charset="utf-8">' + kuralCsp + "<style" + n + ">" +
    "body{font-family:var(--vscode-font-family);color:var(--vscode-foreground);background:var(--vscode-sideBar-background);padding:8px;font-size:var(--vscode-font-size)}" +
    ".cubuk{height:8px;background:var(--vscode-progressBar-background);border-radius:4px;opacity:.9}" +
    ".iz{height:8px;background:var(--vscode-input-background);border-radius:4px;margin-top:4px}" +
    "h4{margin:12px 0 4px;color:var(--vscode-descriptionForeground);font-weight:600}ul{padding-left:16px;margin:0}li{margin:2px 0}.beklenen li{margin:0 0 6px;overflow-wrap:anywhere}" +
    ".dugmeler{display:flex;gap:6px;margin-top:14px}button{flex:1;padding:6px;border:0;border-radius:4px;cursor:pointer;color:var(--vscode-button-foreground);background:var(--vscode-button-background);transition:filter .15s}" +
    "button:hover{background:var(--vscode-button-hoverBackground)}button.ikincil{flex:none;color:var(--vscode-button-secondaryForeground);background:var(--vscode-button-secondaryBackground)}" +
    "button.ikincil:hover{background:var(--vscode-button-secondaryHoverBackground)}button:disabled{opacity:.6}.cubuk{transition:width .6s ease}" +
    "a.git{color:inherit;text-decoration:none;cursor:pointer}a.git:hover{text-decoration:underline;color:var(--vscode-textLink-foreground)}" +
    ".sade{opacity:.75;font-size:.92em}.canli{display:flex;gap:6px;align-items:baseline;flex-wrap:wrap}.adim{padding-left:18px;margin:4px 0 0;font-size:.92em}" +
    ".ajan{margin-top:8px}.uyari{color:var(--vscode-editorWarning-foreground,#d7a000);font-weight:600}" +
    "ul.projeler{list-style:none;padding-left:0}li.proje{margin:4px 0 6px}li.proje .iz,li.proje .cubuk{height:4px}.pdug{display:flex;gap:6px;margin-top:4px}button.pr{padding:2px 8px;font-size:.92em}" +
    ".nabiz{width:8px;height:8px;border-radius:50%;background:var(--vscode-testing-iconPassed,#2bd576);display:inline-block;animation:n 1.4s infinite}@keyframes n{50%{opacity:.25}}" +
    "</style></head><body>" +
    '<div id="govde">' + kenarGovde(veri, canli, projeler, surum) + "</div>" +
    '<div class="dugmeler"><button id="ac">Haritayı aç</button><button id="yenile" class="ikincil" title="Haritayı yeniden üretir (not değişince kendisi de yenilenir)">↻ Yenile</button></div>' +
    "<script" + n + ">const v=acquireVsCodeApi(),y=document.getElementById('yenile');document.getElementById('ac').addEventListener('click',()=>v.postMessage({komut:'ac'}));" +
    "document.addEventListener('click',(e)=>{const b=e.target.closest&&e.target.closest('button.pr');if(b){v.postMessage({komut:b.getAttribute('data-komut'),ad:b.getAttribute('data-ad')});return;}const a=e.target.closest&&e.target.closest('a.git');if(!a)return;e.preventDefault();v.postMessage({komut:'goster',kod:a.getAttribute('data-kod')});});" +
    "y.addEventListener('click',()=>{y.disabled=true;y.textContent='Yenileniyor…';v.postMessage({komut:'yenile'});});" +
    "let son='';window.addEventListener('message',(e)=>{const d=e.data||{};if(typeof d.govde==='string'&&d.govde!==son){son=d.govde;document.getElementById('govde').innerHTML=son;}" +
    "if(d.yenilendi){y.disabled=false;y.textContent='↻ Yenile';}});</script>" +
    "</body></html>";
}

/**
 * Eklenti girişi. vscode ve calistir sınamada sahte verilebilir.
 * @param {any} context vscode.ExtensionContext
 * @param {any} [vscode] vscode API'si; yoksa gerçeği yüklenir
 * @param {typeof yhCalistir} [calistir]
 */
function activate(context, vscode, calistir) {
  calistir = calistir || yhCalistir;
  // @ts-ignore: vscode tipleri kurulu değil (npm bağımlılığı yok); modül çalışma anında VS Code'dan gelir.
  vscode = vscode || require("vscode");
  let panel = null;
  let sonbak = null;
  const durum = context.workspaceState || null;
  const kok = () => {
    const f = vscode.workspace.workspaceFolders;
    return f && f.length ? f[0].uri.fsPath : "";
  };
  const canliGonder = () => { // CANLI.md son adımlar (MOT-HRT-21a): çekmece okur, dosya değişince yenilenir
    if (!panel) return;
    const k = kok();
    let sonuc;
    try { sonuc = { ok: true, ad: "Son adımlar (CANLI.md)", yol: path.join(DURUM.join("/"), "CANLI.md"), md: fs.readFileSync(path.join(k, ...DURUM, "CANLI.md"), "utf8") }; }
    catch (e) { sonuc = { ok: false, hata: "CANLI.md yok (koşu çalışmıyor)" }; }
    const durum = canliDurum(k, Date.now() / 1000);
    if (sonuc.ok && !durum.canli) sonuc.md = sonuc.md.replace(/^# Şimdi yürüyen:/, "# Son yürüyen:");
    panel.webview.postMessage({ canlimd: sonuc, canlidurum: durum });
  };
  let kenarYeniden = () => {};
  let uretHata = ""; // son `yh uret` hatası (Yenile düğmesi sonucu panelde gösterir)
  let surumBak = () => {};
  // Bütün yenilemeler tek sıradan (uretSirasi): düğme sonrası, not değişimi, git değişimi, panel / pencere öne gelince.
  const sira = uretSirasi((bitti) => {
    const k = kok();
    if (!k) { bitti(); return; }
    calistir(k, yenileUretKomutu(k), (err, out, errout) => {
      uretHata = err ? String(errout || err.message).trim().split(/\r?\n/).pop().slice(0, 200) : "";
      if (err && vscode.window.showWarningMessage) vscode.window.showWarningMessage("yh: harita yenilenemedi: " + uretHata);
      kenarYeniden();
      bitti();
    });
  });
  const elleUret = (bitti) => { sira.iste(bitti); };
  const otoAcik = () => { const c = vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh"); return !c || c.get("otomatikYenile") !== false; };
  const otoTetik = otoYenileci((bitti) => elleUret(bitti));
  // Bayatsa yenile: panel ya da pencere öne gelince, son üretimin üzerinden 30 sn geçtiyse
  // (harita.json yoksa üretmez: yh kurulmamış klasörde boşuna komut çalışmasın)
  const bayatsa = () => {
    if (!otoAcik() || sira.mesgul() || !kok()) return;
    let t = 0;
    try { t = fs.statSync(path.join(kok(), ...DURUM, "harita.json")).mtimeMs; } catch (e) { return; }
    if (Date.now() - Math.max(t, sira.sonBitis()) > 30000) elleUret();
  };
  if (kok() && vscode.workspace.createFileSystemWatcher && vscode.RelativePattern) {
    const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(kok(), "yol-haritasi/**/*.md"));
    const f = (u) => { if (otoAcik() && !sira.mesgul()) otoTetik(u && u.fsPath); };
    w.onDidChange(f); w.onDidCreate(f); w.onDidDelete(f);
    context.subscriptions.push(w);
    // Git değişimi (commit, birleştirme, dal değişimi; koşunun kendi commit'i ve terminalden commit dahil):
    // .git/logs/HEAD her birinde eklenir; `git status` ona yazmaz, yenileme kendini tetiklemez.
    let gitZ = null;
    const g = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(kok(), ".git/logs/HEAD"));
    // Commit ve push sonrası sürüm de yeniden bakılır: yh eski ve her şey push edildiyse kendisi güncellenir.
    let surumZ = null;
    const sz = () => { if (surumZ) clearTimeout(surumZ); surumZ = setTimeout(() => { surumZ = null; surumBak(); }, 5000); };
    const gf = () => { sz(); if (!otoAcik()) return; if (gitZ) clearTimeout(gitZ); gitZ = setTimeout(() => { gitZ = null; elleUret(); }, 1500); };
    g.onDidChange(gf); g.onDidCreate(gf);
    context.subscriptions.push(g);
    const gp = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(kok(), ".git/logs/refs/remotes/**")); // push / fetch
    gp.onDidChange(sz); gp.onDidCreate(sz);
    context.subscriptions.push(gp);
    context.subscriptions.push({ dispose: () => { if (surumZ) clearTimeout(surumZ); if (gitZ) clearTimeout(gitZ); } });
  }
  if (vscode.window.onDidChangeWindowState) {
    context.subscriptions.push(vscode.window.onDidChangeWindowState((s) => { if (s && s.focused && panel) bayatsa(); }));
  }
  let surum = null; // son `yh surum --json` özeti: durum çubuğu, kenar paneli ve uyarı aynı veriyi gösterir
  let surumYedek = false; // `yh surum` çalışmadı: yalnız kurulu panel yerel depoyla karşılaştırılır (MOT-HRT-18)
  let eklentiEski = false;
  let durumYenile = () => {};
  let otoNeden = ""; // otomatik güncelleme neden yapılmadı (durum çubuğu ipucu)
  let otoDenenen = ""; // aynı eski durum için otomatik güncelleme bir kez denenir (hata döngüsü yok)
  let otoHata = ""; // son otomatik denemenin durma nedeni (ör. commit'lenmemiş dosya)
  surumBak = () => {
    calistir(kok() || BILGI.depo || require("os").homedir(), surumKomutu(), (err, out) => {
      surum = err ? null : surumOzet(out);
      surumYedek = !surum;
      eklentiEski = surumYedek && !!eskiMi(BILGI);
      otoBak();
      durumYenile();
      kenarYeniden();
    });
  };
  // Yalnız kurulu eklentide (Production): geliştirme / sınama ortamında `yh guncelle` kendiliğinden çalışmaz
  const otoGuncelleAcik = () => {
    if (!vscode.ExtensionMode || context.extensionMode !== vscode.ExtensionMode.Production) return false;
    const c = vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh");
    return !c || c.get("otomatikGuncelle") !== false;
  };
  const otoBak = () => {
    otoNeden = "";
    if (!surum || !surum.eski) { otoDenenen = ""; return; }
    if (!otoGuncelleAcik() || guncelleniyor) return;
    const k = kok();
    const karar = otoGuncelleKarar(surum, !!(k && canliDurum(k, Date.now() / 1000).surucu));
    if (!karar.yap) { otoNeden = karar.neden; return; }
    const imza = JSON.stringify(surum.katmanlar);
    if (imza === otoDenenen) { otoNeden = (otoHata ? otoHata + " · " : "") + "Güncelle'ye bas"; return; }
    otoDenenen = imza;
    eklentiGuncelle(true);
  };
  // Güncelleme sonrası panel ve kenar kokpit yeni dosyalarla baştan çizilir (pencereyi yeniden yüklemeye gerek yok).
  // Yalnız eklentinin kendi kodu (extension.js) değiştiyse pencereyi yeniden yükleme önerilir.
  let panelTazele = () => {};
  let kenarTam = () => {};
  const extOz = () => { try { return require("crypto").createHash("sha256").update(fs.readFileSync(__filename)).digest("hex"); } catch (e) { return ""; } };
  const EXT_ILK = extOz();
  let guncelleniyor = false;
  const eklentiGuncelle = (oto) => {
    oto = oto === true;
    if (surumYedek && !BILGI.depo) { vscode.window.showWarningMessage("yh: eklentinin kaynağı bilinmiyor; `yh kur --vsix` ile yeniden kur."); return; }
    if (guncelleniyor) return;
    guncelleniyor = true;
    const cwd = BILGI.depo || kok() || require("os").homedir();
    calistir(cwd, surumYedek ? yenileKomutu(BILGI.depo) : guncelleKomutu(), (err, out, errout) => {
      guncelleniyor = false;
      if (!surumYedek) surumBak();
      // `yh guncelle` durma nedenini stdout'a yazar
      if (err) {
        const neden = String(out || errout || err.message).trim();
        // Kendiliğinden deneme sessiz kalır: neden durum çubuğu ipucunda (ör. commit'lenmemiş dosya: Güncelle'ye bas)
        if (oto) { otoHata = otoNeden = (neden.split(/\r?\n/).find((s) => /: durdu|: hata/.test(s)) || neden.split(/\r?\n/).pop() || "").slice(0, 200); durumYenile(); return; }
        if (vscode.window.showWarningMessage) vscode.window.showWarningMessage("yh: güncellenemedi: " + neden.slice(0, 300));
        return;
      }
      panelTazele(); kenarTam();
      if (EXT_ILK && extOz() !== EXT_ILK) {
        Promise.resolve(vscode.window.showInformationMessage && vscode.window.showInformationMessage("yh: güncellendi; harita ve kokpit yenilendi. Eklenti kodu da değişti: tamamı için pencereyi yeniden yükle.", "Yeniden yükle")).then((s) => {
          if (s === "Yeniden yükle") vscode.commands.executeCommand("workbench.action.reloadWindow");
        });
      } else if (oto) { if (vscode.window.setStatusBarMessage) vscode.window.setStatusBarMessage("yh: otomatik güncellendi; harita ve kokpit yenilendi", 8000); }
      else if (vscode.window.showInformationMessage) vscode.window.showInformationMessage("yh: güncellendi; harita ve kokpit yenilendi.");
    }, undefined, { sure: UZUN_SURE, env: oto ? { YH_GUNCELLE_OTO: "1" } : {} }); // kişi basmadıysa commit atılmaz
  };
  const ekKasalarOku = () => (vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh").get("ekKasalar")) || [];
  const gonder = () => {
    if (!panel) return;
    const k = kok();
    const veri = jsonOku(path.join(k, ...DURUM, "harita.json")) || {};
    panel.webview.postMessage({
      veri,
      motorbolum: motorBolumu(veri.motorlar),
      canli: canliKod(k, Date.now() / 1000),
      canlidurum: canliDurum(k, Date.now() / 1000),
      duzen: durum && durum.get ? durum.get("yh.duzen") || null : null, // panel düzeni (MOT-HRT-29b)
      sonbak: sonbak,
      beyin: !!beyinIndeks(k, ekKasalarOku()),
      islemDestek: true, // bant düğmelerinin sonucu {bantsonuc} iletisiyle gelir (Yenile düğmesi veriyle değil sonuçla açılır)
    });
  };
  // Panel düğmesinden sonra: önce eldeki hâl hemen, sonra harita yeniden üretilip son hâl gider (Yenile'ye gerek kalmaz).
  // Aynı veri art arda giderse sayfa yeniden çizmez (harita.html veriGeldi).
  const yenileGonder = () => { gonder(); elleUret(gonder); };
  let bekleyenGoster = ""; // kenardan tık panel yeni açılırken geldiyse sayfa hazır olunca gönderilir
  const gosterGonder = (kod) => {
    const kd = String(kod || "");
    if (kd !== "burada" && !/^[A-Za-z0-9._-]+$/.test(kd)) return;
    const vardi = !!panel;
    ac();
    if (vardi && panel) panel.webview.postMessage({ goster: kd });
    else bekleyenGoster = kd;
  };
  let koşuBasi = null;
  if (vscode.window.createStatusBarItem) {
    const sb = vscode.window.createStatusBarItem(vscode.StatusBarAlignment ? vscode.StatusBarAlignment.Left : 1, 0);
    sb.command = "yh.haritayiAc";
    sb.tooltip = "yh: Haritayı aç";
    const yenile = () => {
      const k = kok();
      const eski = !!(surum && surum.eski);
      if (!k && !eski && !eklentiEski) { sb.hide(); return; }
      const veri = jsonOku(path.join(k, ...DURUM, "harita.json"));
      const canli = canliKod(k, Date.now() / 1000);
      sb.text = durumMetni(veri, canli) + (eski ? " · ⚠ yh eski" : eklentiEski ? " · ⚠ eklenti eski" : "");
      sb.command = eski || eklentiEski ? "yh.eklentiyiGuncelle" : "yh.haritayiAc";
      sb.tooltip = eski ? "yh eski; " + (guncelleniyor ? "güncelleniyor…" : "tıkla, güncellensin") + "\n" + surumMetni(surum) + (otoNeden ? "\nOtomatik güncelleme bekliyor: " + otoNeden : "")
        : eklentiEski ? "yh: kurulu harita paneli depodakinden eski; tıkla, güncellensin" : "yh: Haritayı aç";
      sb.show();
      if (canli && !koşuBasi) koşuBasi = anlik(veri, "");
      if (!canli && koşuBasi) {
        const metin = bildirimMetni(veri, koşuBasi);
        koşuBasi = null;
        if (vscode.window.showInformationMessage) vscode.window.showInformationMessage(metin);
      }
    };
    yenile();
    ["harita.json", "kos_canli.json"].forEach((ad) => {
      const k = kok();
      if (!k) return;
      const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(k, DURUM.join("/") + "/" + ad));
      w.onDidChange(yenile); w.onDidCreate(yenile); w.onDidDelete(yenile);
      context.subscriptions.push(w);
    });
    context.subscriptions.push(sb);
    durumYenile = yenile;
    const ilkBakis = setTimeout(surumBak, SURUM_ILK), araliklar = setInterval(surumBak, SURUM_ARALIK);
    [ilkBakis, araliklar].forEach((z) => { if (z.unref) z.unref(); });
    context.subscriptions.push({ dispose: () => { clearTimeout(ilkBakis); clearInterval(araliklar); } });
  }
  const ac = () => {
    const k = kok();
    if (!k) { vscode.window.showWarningMessage("yh: açık klasör yok"); return; }
    if (panel) { panel.reveal(); gonder(); bayatsa(); return; }
    // Otomatik güncelleme sürüyorsa ya da yapılabilecekse kişiye "Güncelle" sorulmaz
    const otoYapar = guncelleniyor || (otoGuncelleAcik() && surum && otoGuncelleKarar(surum, canliDurum(k, Date.now() / 1000).surucu).yap);
    if (((surum && surum.eski) || eklentiEski) && !otoYapar && vscode.window.showWarningMessage) {
      const uyari = eklentiEski ? "yh: kurulu harita paneli depodakinden eski." : "yh eski: " + surum.katmanlar.map((x) => x.ad).join(", ");
      Promise.resolve(vscode.window.showWarningMessage(uyari, "Güncelle")).then((sec) => {
        if (sec === "Güncelle") eklentiGuncelle();
      });
    }
    // retainContextWhenHidden: sekme değişince sayfa baştan yüklenmez (açık okuyucu, kaydırma, yazılan cevap, seçim kalır)
    const secenek = { enableScripts: true, retainContextWhenHidden: true };
    if (vscode.Uri && vscode.Uri.file) secenek.localResourceRoots = [KAYNAK, path.join(__dirname, "media"), path.join(__dirname, "src")].map((d) => vscode.Uri.file(d));
    panel = vscode.window.createWebviewPanel("yhHarita", "yh Harita", vscode.ViewColumn.Beside, secenek);
    const simdiki = jsonOku(path.join(k, ...DURUM, "harita.json")) || {};
    sonbak = sonBakisFark(simdiki, durum ? durum.get("yh.sonBakis") : null);
    if (durum) durum.update("yh.sonBakis", anlik(simdiki, new Date().toISOString().slice(0, 16).replace("T", " ")));
    const wv = panel.webview;
    // Sayfa kurulur; güncellemeden sonra da yeni harita.html / kokpit.js ile yeniden kurulur (panelTazele)
    const htmlKur = () => {
    const ayar = { nonce: nonceUret(), cspSource: wv.cspSource || "" };
    if (wv.asWebviewUri && vscode.Uri && vscode.Uri.file) {
      // MOT-HRT-55: dosya damgası adrese girer; eklenti güncellenince webview önbelleği eski betiği vermez
      const uri = (...p) => {
        const y = path.join(...p);
        let v = "";
        try { v = "?v=" + Math.floor(fs.statSync(y).mtimeMs); } catch (e) { /* dosya yok: damgasız */ }
        return String(wv.asWebviewUri(vscode.Uri.file(y))) + v;
      };
      ayar.kokpitUri = uri(KAYNAK, "kokpit.js");
      ayar.dockUri = uri(__dirname, "media", "vendor", "dockview-core.min.js");
      ayar.dockPanelUri = uri(__dirname, "src", "panel", "dock.js");
      ayar.grafUri = uri(__dirname, "media", "vendor", "cytoscape.min.js");
    }
    wv.html = sayfa(jsonOku(path.join(k, ...DURUM, "harita.json")) || {}, ayar);
    };
    htmlKur();
    const buPanel = panel;
    panelTazele = () => { if (panel === buPanel) htmlKur(); };
    // Canlı bant düğmesinin sonucu (Durdur, Duraklat, Devam, Başlat, Yenile, Vekil): panelde düğmenin yanında yazılır
    const bantSonuc = (ad, ok, metin) => { if (panel) panel.webview.postMessage({ bantsonuc: { ad, ok: !!ok, metin: String(metin || "") } }); };
    if (panel.webview.onDidReceiveMessage) panel.webview.onDidReceiveMessage((m) => {
      if (m && m.hazir) { // sayfa betiği yüklendi: ilk ileti kaybolmasın, kenardan bekleyen tık gitsin
        gonder();
        if (bekleyenGoster && panel) { panel.webview.postMessage({ goster: bekleyenGoster }); bekleyenGoster = ""; }
        return;
      }
      if (m && m.dosya) { // kanıttaki / koşu sonundaki dosya adı: depo içindeki dosya editörde açılır
        const y = dosyaYolu(k, m.dosya.yol);
        if (!y) { vscode.window.showWarningMessage("yh: dosya bulunamadı ya da depo dışında: " + String(m.dosya.yol || "").slice(0, 120)); return; }
        vscode.workspace.openTextDocument(vscode.Uri.file(y)).then((doc) => vscode.window.showTextDocument(doc, { preview: true }));
        return;
      }
      if (m && m.duzen !== undefined) { // panel düzeni çalışma alanında saklanır: pencere kapanınca da kalır (MOT-HRT-29b)
        if (durum && durum.update && (m.duzen === null || typeof m.duzen === "object")) durum.update("yh.duzen", m.duzen);
        return;
      }
      if (m && m.cevap) {
        const args = cevapKomutu(k, m.cevap, bugunTarih(new Date()));
        if (!args) { // geçersiz cevap: panel "gönderiliyor…"da kalmasın (MOT-HRT-26)
          if (panel) panel.webview.postMessage({ cevapsonuc: { kod: String((m.cevap && m.cevap.kod) || ""), ok: false, hata: "geçersiz cevap" } });
          return;
        }
        calistir(k, args, (err, out, errout) => {
          if (err) {
            const hata = String(errout || err.message).trim().slice(0, 200);
            vscode.window.showWarningMessage("yh: cevap yazılamadı: " + hata);
            if (panel) panel.webview.postMessage({ cevapsonuc: { kod: m.cevap.kod, ok: false, hata: hata } });
          } else { // sonuç panelde ("gönderildi", kart düşer): ayrıca bildirim açılmaz
            if (panel) panel.webview.postMessage({ cevapsonuc: { kod: m.cevap.kod, ok: true } });
            yenileGonder();
          }
        });
        return;
      }
      if (m && m.ikinci) { // Ajan başlat: motor denetler, maddeyi öne alır, koşuyu başlatır; sonuç panelde, canlı bant izler
        const dk = ikinciKomutu(k, m.ikinci);
        const kod = String((m.ikinci && m.ikinci.kod) || "");
        const don = (o) => { if (panel) panel.webview.postMessage({ ikincisonuc: Object.assign({ kod }, o) }); };
        if (!dk) { don({ ok: false, red: ["geçersiz madde kodu"], uyari: [] }); return; }
        calistir(k, dk, (err, out, errout) => { // red / uyarıda çıkış kodu 1 / 2: çıktı yine okunur
          const q = ikinciKarar(m.ikinci, out);
          if (!q.ok && q.red[0] === "denetim okunamadı" && (errout || err)) q.red = [String(errout || (err && err.message) || "").trim().split(/\r?\n/).pop().slice(0, 200)];
          don(q);
          if (q.ok) { canliHafif(); yenileGonder(); kenarYeniden(); }
        }, undefined, { sure: UZUN_SURE }); // devret önce sorun / ders maddelerini hazırlar: 60 sn'yi aşabilir
        return;
      }
      if (m && m.plan) { // VS Code'da aç: maddenin plan notu (yoksa açılır) editörde
        const pk = planKomutu(k, m.plan.kod);
        if (!pk) return;
        calistir(k, pk, (err, out, errout) => {
          const p = err ? null : planYolu(out);
          const y = p && dosyaYolu(k, p.yol);
          if (!y) { vscode.window.showWarningMessage("yh: plan notu açılamadı: " + String(errout || out || (err && err.message) || "").trim().slice(0, 200)); return; }
          vscode.workspace.openTextDocument(vscode.Uri.file(y)).then((doc) => vscode.window.showTextDocument(doc, { preview: false }));
        });
        return;
      }
      if (m && m.uzakbaslat) { // Laptopta başlat: sonuç bantta, koşu canlı bantta izlenir
        const uk = uzakKomutu(k, m.uzakbaslat);
        const don = (o) => { if (panel) panel.webview.postMessage({ uzaksonuc: o }); };
        if (!uk) { don({ ok: false, metin: "geçersiz makine adı" }); return; }
        calistir(k, uk, (err, out, errout) => {
          let r = null;
          try { r = JSON.parse(String(out || "").trim().split(/\r?\n/).pop()); } catch (e) { r = null; }
          const ok = !!(r && r.cikis === 0);
          const metin = r ? String(r.metin || "").replace(/^RED: /, "") : String(errout || (err && err.message) || "").trim().split(/\r?\n/).pop().slice(0, 200);
          don({ ok, metin });
          if (ok) { canliHafif(); yenileGonder(); kenarYeniden(); }
        }, undefined, { sure: UZUN_SURE });
        return;
      }
      if (m && m.kosbaslat) { // Canlı bant: Koşuyu başlat (/yh-kos ile aynı); bant izleyiciyle canlıya döner
        calistir(k, kosBaslatKomutu(k), (err, out, errout) => {
          const s = err ? komutHatasi(err, out, errout) : baslatMetni(k, out);
          if (err) vscode.window.showWarningMessage("yh: koşu başlatılamadı: " + s);
          bantSonuc("kosbaslat", !err, err ? "Koşu başlatılamadı: " + s : s);
          canliHafif(); yenileGonder(); kenarYeniden();
        }, undefined, { sure: UZUN_SURE });
        return;
      }
      if (m && m.vekil) { // Canlı bant: Vekili aç (`yh vekil ac`); kritik olmayan sorular önerilen seçenekle cevaplanır
        calistir(k, vekilKomutu(k), (err, out, errout) => {
          const s = err ? komutHatasi(err, out, errout) : String(out).trim().split(/\r?\n/).pop().slice(0, 200);
          if (err) vscode.window.showWarningMessage("yh: vekil açılamadı: " + s);
          bantSonuc("vekil", !err, err ? "Vekil açılamadı: " + s : s);
          canliHafif();
        });
        return;
      }
      if (m && m.eylem) {
        const e = eylemKomutu(m.eylem);
        if (!e) return;
        if (!vscode.window.createTerminal) return;
        const t = vscode.window.createTerminal({ name: "yh", cwd: k });
        t.show();
        t.sendText(e.metin, e.calistir);
        return;
      }
      if (m && (m.duraklat || m.devam) && !m.hesap) {
        const ad = m.devam ? "devam" : "duraklat";
        const dk = duraklatKomutu(k, m.duraklat || m.devam, !!m.devam);
        if (!dk) { bantSonuc(ad, false, "Geçersiz madde kodu"); return; }
        calistir(k, dk, (err, out, errout) => {
          const s = err ? komutHatasi(err, out, errout) : String(out).trim().slice(0, 200);
          if (err) vscode.window.showWarningMessage("yh: " + (m.devam ? "devam" : "duraklatma") + " yazılamadı: " + s);
          bantSonuc(ad, !err, err ? (m.devam ? "Devam edilemedi: " : "Duraklatılamadı: ") + s : s);
          canliHafif(); yenileGonder();
        });
        return;
      }
      if (m && m.hesap) {
        const ek = vscode.workspace.getConfiguration ? vscode.workspace.getConfiguration("yh").get("hesaplar") : [];
        const ev = require("os").homedir();
        const hk = hesapKomutu(k, m.hesap, hesapListe(ev, ek), ev);
        if (!hk || !vscode.window.createTerminal) return;
        const terminalAc = () => calistir(k, hk.ara, () => { // ara kayıt yazılamasa da terminal açılır; kayıt yardımcıdır
          const env = Object.assign({}, hk.env);
          const t = vscode.window.createTerminal({ name: "yh " + m.hesap.ad, cwd: k, env });
          t.show();
          t.sendText(hk.metin, false);
          yenileGonder();
        });
        const dv = m.hesap.devam ? duraklatKomutu(k, m.hesap, true) : null; // Duraklatıldı bandından: önce işaret kalkar (MOT-HRT-37d)
        if (dv) calistir(k, dv, () => { terminalAc(); canliHafif(); });
        else terminalAc();
        return;
      }
      if (m && m.yenile) { // aynı üretim sırası: otomatik yenileme sürerken basılırsa ikinci üretim ona eklenir
        // Beklemeden: diskteki son hâl hemen çizilir; `yh uret` (~10 sn) bitince yenisi gelir, sonuç bantta yazılır
        gonder(); canliHafif();
        elleUret(() => { gonder(); canliHafif(); bantSonuc("yenile", !uretHata, uretHata ? "Harita yenilenemedi: " + uretHata : "Harita yenilendi"); });
        return;
      }
      if (m && m.kosislem) { // Koşu sonu düğmesi (MOT-HRT-34b): öneri -> onay penceresi -> uygula; onaysız hiçbir şey yazılmaz
        const ad = String(m.kosislem.ad || "");
        const bitir = (ok, metin, yap) => { if (panel) panel.webview.postMessage({ kosislemsonuc: { ad, ok, metin } }); if (yap) yenileGonder(); else gonder(); };
        if (!Object.prototype.hasOwnProperty.call(KOS_ISLEM, ad)) return; // beyaz liste dışı ad (ör. "constructor") yok sayılır
        if (canliDurum(k, Date.now() / 1000).surucu) {
          vscode.window.showWarningMessage("yh: koşu sürüyor; " + KOS_ISLEM[ad].etiket + " koşu bitince yapılır.");
          bitir(false, "Koşu sürüyor, bitince dene.");
          return;
        }
        const sor = (oneriCikti) => {
          const o = kosIslemOnay(ad, oneriCikti);
          const p = vscode.window.showWarningMessage(o.metin, { modal: true, detail: o.ayrinti }, o.dugme);
          Promise.resolve(p).then((secim) => {
            if (secim !== o.dugme) { bitir(false, "Vazgeçildi; hiçbir şey yapılmadı."); return; }
            calistir(k, kosIslemKomutu(k, ad, "uygula"), (err, out, errout) => {
              const s = String(err ? errout || err.message : out).trim().slice(0, 300);
              if (err) vscode.window.showWarningMessage("yh: " + o.dugme + " olmadı: " + s);
              bitir(!err, s, true); // başarı sonucu panelde düğmenin yanında; hata olsa da (kısmi commit) harita yenilenir
            }, undefined, { sure: UZUN_SURE });
          }, () => bitir(false, "Onay penceresi açılamadı."));
        };
        if (!KOS_ISLEM[ad].oneri) { sor(""); return; }
        calistir(k, kosIslemKomutu(k, ad, "oneri"), (err, out, errout) => {
          if (err) { // öneri alınamadıysa pencere açılmaz: neyin yapılacağı görülmeden onay istenmez
            const s = String(errout || err.message).trim().slice(0, 200);
            vscode.window.showWarningMessage("yh: " + KOS_ISLEM[ad].etiket + " önerisi alınamadı: " + s);
            bitir(false, s);
            return;
          }
          sor(out);
        }, undefined, { sure: UZUN_SURE });
        return;
      }
      if (m && m.dur) {
        calistir(k, durKomutu(k), (err, out, errout) => {
          const s = err ? komutHatasi(err, out, errout) : String(out).trim().slice(0, 200);
          if (err) vscode.window.showWarningMessage("yh: durdurma isteği yazılamadı: " + s);
          bantSonuc("dur", !err, err ? "Durdurulamadı: " + s : s || "Durdurma isteği yazıldı; eldeki iş bitince durur");
          canliHafif(); yenileGonder();
        });
        return;
      }
      if (m && m.iste) {
        const args = isteKomutu(k, m.iste);
        if (!args) return;
        calistir(k, args, (err, out, errout) => {
          if (err) vscode.window.showWarningMessage("yh: istek yazılamadı: " + String(errout || err.message).slice(0, 200));
          else { if (vscode.window.showInformationMessage) vscode.window.showInformationMessage("yh: " + String(out).trim().slice(0, 120)); yenileGonder(); }
        });
        return;
      }
      if (m && m.canlimd) { canliGonder(); return; }
      if (m && m.beyin) {
        const ek = ekKasalarOku();
        const y = beyinIndeks(k, ek);
        if (panel) panel.webview.postMessage({ notsonuc: y ? notOku(k, y, ek) : { ok: false, hata: "BEYİN kasası ayarlı değil" } });
        return;
      }
      if (m && m.okuyucu) {
        const ek = (vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh").get("ekKasalar")) || [];
        const y = okuyucuYolu(k, m.okuyucu, ek);
        const sonuc = y ? notOku(k, y, ek) : { ok: false, hata: "not bulunamadı" };
        if (panel) panel.webview.postMessage({ notsonuc: sonuc });
        return;
      }
      if (m && m.ara) {
        const ek = (vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh").get("ekKasalar")) || [];
        if (panel) panel.webview.postMessage({ arasonuc: notAra(k, m.ara.q, ek) });
        return;
      }
      if (m && m.editorde) {
        const ek = (vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh").get("ekKasalar")) || [];
        const y = notYolu(k, m.editorde.yol, ek);
        if (!y) { vscode.window.showWarningMessage("yh: not açılamadı"); return; }
        vscode.workspace.openTextDocument(vscode.Uri.file(y)).then((doc) => vscode.window.showTextDocument(doc));
        return;
      }
      if (m && m.not) {
        const ek = (vscode.workspace.getConfiguration && vscode.workspace.getConfiguration("yh").get("ekKasalar")) || [];
        const sonuc = notOku(k, m.not.yol, ek);
        if (panel) panel.webview.postMessage({ notsonuc: Object.assign({ istek: String(m.not.yol || "") }, sonuc) });
        return;
      }
      const a = m && m.ac;
      if (!a) return;
      const b = bul(k, a.tur, a.ref);
      if (!b) { vscode.window.showWarningMessage("yh: not bulunamadı: " + a.ref); return; }
      vscode.workspace.openTextDocument(vscode.Uri.file(b.yol)).then((doc) =>
        vscode.window.showTextDocument(doc, { selection: new vscode.Range(b.satir, 0, b.satir, 0) }));
    });
    // kos_canli.json her ajan adımında değişir: tüm veri değil yalnız canlı bant gider (yazılan cevap silinmesin)
    const canliHafif = () => { if (panel) panel.webview.postMessage({ canli: canliKod(k, Date.now() / 1000), canlidurum: canliDurum(k, Date.now() / 1000) }); };
    const izleyiciler = ["harita.json", "kos_canli.json", "CANLI.md"].map((ad) => {
      const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(k, DURUM.join("/") + "/" + ad));
      const f = ad === "CANLI.md" ? canliGonder : ad === "kos_canli.json" ? canliHafif : gonder;
      w.onDidChange(f); w.onDidCreate(f); w.onDidDelete(f);
      return w;
    });
    panel.onDidDispose(() => { izleyiciler.forEach((w) => w.dispose()); panel = null; sonbak = null; });
    if (panel.onDidChangeViewState) panel.onDidChangeViewState((e) => { if (e && e.webviewPanel && e.webviewPanel.visible) bayatsa(); });
    gonder();
    bayatsa(); // açılışta disktekini hemen çizer, 30 sn'den eskiyse yeniden üretir
  };
  if (vscode.window.registerWebviewViewProvider) {
    let gorunum = null;
    let projeler = null; // son `proje liste` sonucu (MOT-PRJ-4a); komut sürerken kenar eski listeyi gösterir
    let projeSuruyor = false;
    // İlk çizim (ve görünüm yeniden açılınca) tam sayfa; sonrası yalnız gövde iletisi: sayfa yeniden yüklenmez,
    // ajan adımlarında tık kaybolmaz. Art arda gelen dosya olayları 150 ms'de tek çizimde birleşir.
    let kenarYuklu = false, kenarZ = null;
    const kenarCiz = (tam) => {
      kenarZ = null;
      if (!gorunum) return;
      const k = kok();
      const veri = jsonOku(path.join(k, ...DURUM, "harita.json")) || {}, cd = canliDurum(k, Date.now() / 1000);
      if (tam || !kenarYuklu || !gorunum.webview.postMessage) {
        kenarYuklu = true;
        gorunum.webview.html = kenarSayfa(veri, { nonce: nonceUret(), cspSource: gorunum.webview.cspSource || "" }, cd, projeler, surum);
      } else gorunum.webview.postMessage({ govde: kenarGovde(veri, cd, projeler, surum) });
    };
    const kenarYaz = () => { if (gorunum && !kenarZ) kenarZ = setTimeout(() => kenarCiz(false), 150); };
    const kenarBitti = () => { kenarCiz(false); if (gorunum && kenarYuklu && gorunum.webview.postMessage) gorunum.webview.postMessage({ yenilendi: true }); };
    const projeTazele = () => {
      const k = kok();
      if (!gorunum || projeSuruyor || !k || !motorVar(k)) return;
      projeSuruyor = true;
      calistir(k, projeKomutu(k), (err, out) => {
        projeSuruyor = false;
        const l = err ? null : projeOzet(out);
        if (l) projeler = l;
        kenarCiz(false);
      });
    };
    kenarYeniden = () => { kenarBitti(); projeTazele(); };
    kenarTam = () => kenarCiz(true); // güncelleme sonrası kenar kokpit yeni sayfayla
    const projeKosan = new Set(); // onay ya da komut beklerken ikinci tık yok sayılır
    const projeYap = (i) => {
      if (!fs.existsSync(i.kok)) { vscode.window.showWarningMessage("yh: " + i.ad + ": klasör yok: " + i.kok); return; }
      if (i.is === "ac") { vscode.commands.executeCommand("vscode.openFolder", vscode.Uri.file(i.kok), { forceNewWindow: true }); return; }
      if (projeKosan.has(i.kok)) return;
      if (!fs.existsSync(path.join(i.kok, ".yolharitasi.toml"))) { vscode.window.showWarningMessage("yh: " + i.ad + ": yh kurulu değil (/yh-kur)"); return; }
      projeKosan.add(i.kok);
      Promise.resolve(vscode.window.showWarningMessage("yh: " + i.ad + " projesinde koşu başlatılsın mı? " + i.kok, { modal: true }, "Koş")).then((s) => {
        if (s !== "Koş") { projeKosan.delete(i.kok); return; }
        calistir(i.kok, kosBaslatKomutu(i.kok), (err, out, errout) => {
          projeKosan.delete(i.kok);
          const m = String(err ? errout || err.message : out).trim().split(/\r?\n/)[0].slice(0, 200);
          if (err) vscode.window.showWarningMessage("yh: " + i.ad + ": koşu başlatılamadı: " + m);
          else if (vscode.window.showInformationMessage) vscode.window.showInformationMessage("yh: " + i.ad + ": " + m);
          projeTazele();
        }, undefined, { sure: UZUN_SURE });
      }, () => { projeKosan.delete(i.kok); });
    };
    context.subscriptions.push(vscode.window.registerWebviewViewProvider("yh.kenar", {
      resolveWebviewView(g) {
        gorunum = g; kenarYuklu = false;
        g.webview.options = { enableScripts: true };
        if (g.webview.onDidReceiveMessage) g.webview.onDidReceiveMessage((m) => {
          if (m && m.komut === "ac") vscode.commands.executeCommand("yh.haritayiAc");
          if (m && m.komut === "yenile") elleUret(); // bitince kenarYeniden düğmeyi geri getirir (hata olsa da)
          if (m && m.komut === "goster") gosterGonder(m.kod); // kenardaki iş tıkı: harita açılır, işin tanımı gösterilir
          if (m && m.komut === "guncelle") eklentiGuncelle();
          const pi = projeIslemi(m, projeler);
          if (pi) projeYap(pi);
        });
        if (g.onDidChangeVisibility) g.onDidChangeVisibility(() => { if (g.visible) kenarCiz(true); }); // gizliyken kaçan iletiler: tam çizim
        if (g.onDidDispose) g.onDidDispose(() => { gorunum = null; kenarYuklu = false; });
        kenarCiz(true);
        projeTazele();
      },
    }, { webviewOptions: { retainContextWhenHidden: true } }));
    const k0 = kok();
    if (k0 && vscode.workspace.createFileSystemWatcher) {
      ["harita.json", "kos_canli.json", "CANLI.md"].forEach((ad) => { // MOT-HRT-28e: ajan adımında kenar kokpit de yenilenir
        const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(k0, DURUM.join("/") + "/" + ad));
        w.onDidChange(kenarYaz); w.onDidCreate(kenarYaz); w.onDidDelete(kenarYaz);
        context.subscriptions.push(w);
      });
    }
    // Donmuş koşuda dosya değişmez: süreler ve takılma uyarısı için canlıyken 30 sn'de bir yeniden çizilir (MOT-HRT-49b)
    const nabiz = setInterval(() => { if (gorunum && kok() && canliDurum(kok(), Date.now() / 1000).canli) kenarYaz(); }, 30000);
    if (nabiz.unref) nabiz.unref();
    context.subscriptions.push({ dispose: () => clearInterval(nabiz) });
  }
  if (vscode.window.createTreeView && vscode.EventEmitter) { // Dosya Merkezi (EKO-KPT-5a): açık proje + bağlı projeler
    require("./src/dosya").kaydet(context, vscode, () => new Promise((coz) => {
      const k = kok(), acik = k ? [{ ad: path.basename(k), kok: k }] : [];
      if (!k || !motorVar(k)) { coz(acik); return; }
      calistir(k, projeKomutu(k), (err, out) => coz(acik.concat((err ? null : projeOzet(out)) || [])));
    }));
  }
  if (vscode.window.createTreeView && vscode.window.registerWebviewViewProvider) { // Çıktı kartları (EKO-KPT-6a)
    require("./src/cikti").kaydet(context, vscode, () => new Promise((coz) => {
      const k = kok();
      if (!k) { coz(null); return; }
      calistir(k, ["-3.12", "-m", "yolharitasi", "--kok", k, "eko", "veri", "cikti", "--json"], (err, out) => {
        try { coz(err ? null : JSON.parse(String(out)).cikti); } catch (e) { coz(null); }
      });
    }));
  }
  context.subscriptions.push(vscode.commands.registerCommand("yh.eklentiyiGuncelle", eklentiGuncelle));
  context.subscriptions.push(vscode.commands.registerCommand("yh.yenile", () => elleUret()));
  context.subscriptions.push(vscode.commands.registerCommand("yh.haritayiAc", ac));
}

function deactivate() {}

module.exports = { baslatMetni, kenarBeklenen, motorBolumu, projeIslemi, uzakKomutu, kosOzeti, projeKomutu, motorVar, projeOzet, kenarProjeler, dosyaYolu, uretSirasi, UZUN_SURE, otoYenileci,geriBaglar, geriOnbellekYeni, bagAdlari, bagCoz, kenarCanli, canliDurum, pidYasiyor, beyinIndeks, notAra, okuyucuYolu, notYolu, notSadelestir, notOku, KAYNAK, MOTOR, ozet, eskiMi, yenileKomutu, kenarSayfa, kacis, anlik, sonBakisFark, bildirimMetni, activate, deactivate, sayfa, csp, nonceUret, canliKod, bul, durumMetni, cevapKomutu, durKomutu, yenileUretKomutu, KOS_ISLEM, kosIslemKomutu, kosIslemOnay, duraklatKomutu, duraklatilanlar, isteKomutu, eylemKomutu, ikinciKomutu, ikinciKarar, planKomutu, planYolu, kosBaslatKomutu, kenarGovde, bugunTarih, pyBaslat, hesapEtiketi, hesapListe, hesapKomutu, surumKomutu, guncelleKomutu, surumOzet, kenarSurum, otoGuncelleKarar, komutHatasi, vekilKomutu, kisiVekil };
