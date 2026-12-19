// Çok proje kenar listesi ve Motorlar bölümü (EKO-CKR-4a: extension.js'ten ayrıldı).
"use strict";
const fs = require("fs");
const path = require("path");
const { kacis } = require("../ortak/kacis");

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

// O projede aç, Kokpitte aç ve Koş (MOT-PRJ-4b + 2 kademeli Grup→Proje seçici):
// görünüm yalnız proje adını yollar; kök son `proje liste` sonucundan veya sürücüden alınır.
// Koş yalnız yh kurulu hedefte ve kişi onay penceresinde "Koş" derse başlar.
const MERKEZ_AD = "__merkez__";
const GRUP_SIRA = ["merkez", "motorlar", "projeler", "servisler", "alanlar", "diger"];
const GRUP_AD = {
  merkez: "★ Varez-Merkez (Çoklu Ağ)",
  motorlar: "Varez-Motorlar",
  projeler: "Varez-Projeler",
  servisler: "Varez-Servisler",
  alanlar: "Çalışma Alanları",
  diger: "Diğer",
};

function _grupAnahtari(d) {
  const g = String((d && d.grup) || "").trim().toLowerCase();
  return GRUP_SIRA.includes(g) ? g : "diger";
}

function gruplari(liste, surucu) {
  if (!Array.isArray(liste) || !liste.length) return [];
  const s = surucu && surucu.ad && surucu.kok
    ? { ad: String(surucu.ad), kok: String(surucu.kok), grup: "merkez", surucu: true, kurulu: true }
    : null;
  const kova = {};
  GRUP_SIRA.forEach((g) => { kova[g] = []; });
  kova.merkez.push({ ad: MERKEZ_AD, etiket: "★ Tüm Varez-Merkez (Çoklu Ağ)", merkez: true, kok: s ? s.kok : "" });
  if (s) {
    kova.merkez.push(s);
    kova.motorlar.push(s);
  }
  liste.forEach((d) => {
    if (!d || typeof d !== "object" || !d.ad) return;
    const g = _grupAnahtari(d);
    if (!kova[g].some((x) => x.ad === d.ad)) kova[g].push(d);
    if (g === "merkez" && !kova.motorlar.some((x) => x.ad === d.ad)) kova.motorlar.push(d);
  });
  return GRUP_SIRA
    .filter((g) => {
      if (g === "merkez") return kova.merkez.length > 1;
      return kova[g].length > 0;
    })
    .map((g) => ({ anahtar: g, etiket: GRUP_AD[g] || g, ogeler: kova[g] }));
}

function kenarSecici(liste, secim, surucu) {
  const gs = gruplari(liste, surucu);
  if (!gs.length) return "";
  const sec = secim && typeof secim === "object" ? secim : {};
  let secGrup = gs.find((g) => g.anahtar === sec.grup) || gs[0];
  const hedefAd = sec.merkez ? MERKEZ_AD : (sec.ad || (surucu && surucu.ad) || "");
  if (sec.ad && !secGrup.ogeler.some((o) => o.ad === hedefAd)) {
    const bulunan = gs.find((g) => g.ogeler.some((o) => o.ad === hedefAd));
    if (bulunan) secGrup = bulunan;
  }
  const seciliOge = secGrup.ogeler.find((o) => o.ad === hedefAd) || secGrup.ogeler[0];
  const grupOpt = gs.map((g) =>
    '<option value="' + kacis(g.anahtar) + '"' + (g.anahtar === secGrup.anahtar ? " selected" : "") + ">" + kacis(g.etiket) + "</option>"
  ).join("");
  const projeOpt = secGrup.ogeler.map((o) => {
    const etiket = o.etiket || (o.surucu ? o.ad + " (Ana)" : o.ad);
    return '<option value="' + kacis(o.ad) + '"' + (o.ad === seciliOge.ad ? " selected" : "") + ">" + kacis(etiket) + "</option>";
  }).join("");
  const cekirdekSayisi = secGrup.ogeler.filter((o) => !o.merkez).length;
  const aktifYazi = seciliOge.merkez
    ? "Aktif: ★ Varez-Merkez (" + cekirdekSayisi + " çekirdek proje)"
    : "Aktif: " + (seciliOge.ad || "");
  return '<div class="psec">' +
    '<select id="yh-grup" class="psel" data-sec="grup" aria-label="Grup">' + grupOpt + "</select>" +
    '<select id="yh-proje" class="psel" data-sec="proje" aria-label="Proje">' + projeOpt + "</select>" +
    '<div class="paktif sade">' + kacis(aktifYazi) + "</div></div>";
}

function merkezAgGovde(surucuVeri, surucuAd, liste) {
  const sp = (surucuVeri && surucuVeri.pano) || {};
  const sb = sp.bitis || {};
  const sBiten = Number(sb.biten) || 0;
  const sToplam = Number(sb.toplam) || 0;
  const sYuzde = sb.yuzde != null ? Math.max(0, Math.min(100, Number(sb.yuzde) || 0)) : (sToplam ? Math.floor((100 * sBiten) / sToplam) : 0);
  const sSoru = Number((sp.kisiden && sp.kisiden.sayi) || 0);
  const tumListe = Array.isArray(liste) ? liste : [];
  const merkezListe = tumListe.filter((d) => d && d.grup === "merkez");
  const secilen = merkezListe.length ? merkezListe : tumListe.filter((d) => d && d.kurulu);

  let topBiten = sBiten, topToplam = sToplam, topSoru = sSoru, topYarim = 0;
  secilen.forEach((d) => {
    if (!d.kurulu) return;
    topBiten += Number(d.biten) || 0;
    topToplam += Number(d.toplam) || 0;
    topSoru += Number(d.soru) || 0;
    topYarim += Array.isArray(d.yarim) ? d.yarim.length : 0;
  });
  const topYuzde = topToplam ? Math.floor((100 * topBiten) / topToplam) : 0;

  const kart = (ad, y, ozet, kurulu, kokVar) => {
    const yy = Math.max(0, Math.min(100, Number(y) || 0));
    const dug = kokVar
      ? '<div class="pdug">' +
        '<button class="ikincil pr" data-komut="projesec" data-ad="' + kacis(ad) + '" title="Bu pencerede kokpitte aç">Kokpitte aç</button>' +
        '<button class="ikincil pr" data-komut="projedosya" data-ad="' + kacis(ad) + '" title="Dosyalar panelinde aç">Dosyalar</button>' +
        '<button class="ikincil pr" data-komut="projeac" data-ad="' + kacis(ad) + '" title="Projeyi yeni VS Code penceresinde açar">Yeni pencere</button>' +
        (kurulu ? '<button class="ikincil pr" data-komut="projekos" data-ad="' + kacis(ad) + '" title="O projenin haritasında koşuyu başlatır (onay sorulur)">Koş</button>' : "") +
        "</div>"
      : "";
    return '<div class="merkez-kart"><div><b>' + kacis(ad) + "</b>" + (kurulu ? " %" + yy : ' <span class="sade">yh kurulu değil</span>') + "</div>" +
      (kurulu ? '<div class="iz"><div class="cubuk" style="width:' + yy + '%"></div></div>' : "") +
      (ozet ? '<div class="sade">' + kacis(ozet) + "</div>" : "") + dug + "</div>";
  };

  const sAd = surucuAd || "Merkez";
  const sOzet = [sp.simdi && sp.simdi.kod ? "sıradaki " + sp.simdi.kod : "", sSoru ? sSoru + " soru" : ""].filter(Boolean).join(" · ");
  const kartlar = [kart(sAd, sYuzde, sOzet, true, true)];
  secilen.forEach((d) => {
    if (!d.kurulu) {
      kartlar.push(kart(d.ad, 0, d.hata || "yh kurulu değil", false, !!d.kok && d.hata !== "klasör yok"));
      return;
    }
    const ek = [d.imlec ? ("sıradaki " + d.imlec + (d.imlec_baslik ? " " + d.imlec_baslik : "")) : "sırada iş yok",
      (d.yarim || []).length ? d.yarim.length + " yarım" : "",
      d.soru ? d.soru + " soru" : ""].filter(Boolean).join(" · ");
    kartlar.push(kart(d.ad, d.yuzde, ek, true, !!d.kok && d.hata !== "klasör yok"));
  });

  return '<h4>★ Varez-Merkez Çoklu Ağı</h4>' +
    "<div><b>%" + topYuzde + "</b> tamam (" + topBiten + " / " + topToplam + ")</div>" +
    '<div class="iz"><div class="cubuk" style="width:' + topYuzde + '%"></div></div>' +
    '<div class="sade">' + topSoru + " açık soru · " + topYarim + " yarım iş · " + (1 + secilen.length) + " çekirdek proje</div>" +
    kartlar.join("");
}

function projeIslemi(m, liste, surucu) {
  if (!m || !Array.isArray(liste)) return null;
  if (m.komut === "grupsec") return { is: "grupsec", grup: String(m.grup || "") };
  if (m.komut === "projesec") {
    if (m.ad === MERKEZ_AD) return { is: "sec", ad: MERKEZ_AD, kok: surucu && surucu.kok ? String(surucu.kok) : "", merkez: true };
    if (surucu && m.ad === surucu.ad && surucu.kok) return { is: "sec", ad: String(surucu.ad), kok: String(surucu.kok), merkez: false };
    const d = liste.find((x) => x.ad === m.ad);
    if (!d || !d.kok) return null;
    return { is: "sec", ad: String(d.ad), kok: String(d.kok), merkez: false };
  }
  if (m.komut === "projedosya") {
    if (surucu && m.ad === surucu.ad && surucu.kok) return { is: "dosya", ad: String(surucu.ad), kok: String(surucu.kok) };
    const d = liste.find((x) => x.ad === m.ad);
    if (!d || !d.kok) return null;
    return { is: "dosya", ad: String(d.ad), kok: String(d.kok) };
  }
  if (m.komut !== "projeac" && m.komut !== "projekos") return null;
  const d = liste.find((x) => x.ad === m.ad);
  if (!d || !d.kok) return null;
  const kos = m.komut === "projekos";
  if (kos && !d.kurulu) return null;
  return { is: kos ? "kos" : "ac", ad: String(d.ad), kok: String(d.kok) };
}

function projeDugmeleri(d) {
  if (!d.kok || d.hata === "klasör yok") return "";
  const b = (komut, yazi, ipucu) => '<button class="ikincil pr" data-komut="' + komut + '" data-ad="' + kacis(d.ad) + '" title="' + ipucu + '">' + yazi + "</button>";
  return '<div class="pdug">' + b("projesec", "Kokpitte aç", "Aynı pencerede kokpit ve dosyaları bu projeye geçirir") +
    b("projeac", "O projede aç", "Projeyi yeni VS Code penceresinde açar") +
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

module.exports = {
  MERKEZ_AD,
  GRUP_SIRA,
  GRUP_AD,
  gruplari,
  kenarSecici,
  merkezAgGovde,
  projeKomutu,
  motorVar,
  projeOzet,
  projeIslemi,
  projeDugmeleri,
  kenarProjeler,
  motorBolumu,
  MOTOR_DINLE,
};
