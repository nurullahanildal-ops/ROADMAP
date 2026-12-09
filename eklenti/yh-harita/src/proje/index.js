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

module.exports = { projeKomutu, motorVar, projeOzet, projeIslemi, projeDugmeleri, kenarProjeler, motorBolumu, MOTOR_DINLE };
