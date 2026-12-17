// Sürüm durumu ve otomatik güncelleme kararı (EKO-CKR-4a: extension.js'ten ayrıldı).
"use strict";
const { kacis } = require("../ortak/kacis");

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
// Otomatik güncelleme kararı: yh eski, depo çekimi gerekiyorsa push edilmemiş commit olmamalı ve koşu sürmemeli.
// Yalnız yerel katmanlar (skill/komut veya VS Code paneli) eskiyse commit/koşu beklemeden otomatik eşitlenir.
function otoGuncelleKarar(s, kosuyor) {
  if (!s || !s.eski) return { yap: false, neden: "" };
  const depoEski = Array.isArray(s.katmanlar) && s.katmanlar.some((k) => k.anahtar === "depo");
  if (!depoEski) return { yap: true, neden: "" };
  if (s.onde == null) return { yap: false, neden: "push durumu okunamadı" };
  if (s.onde > 0) return { yap: false, neden: "push edilmemiş " + s.onde + " commit var; push edilince kendisi güncellenir" };
  if (kosuyor) return { yap: false, neden: "koşu sürüyor; depo çekimi koşu bitince yapılır" };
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

module.exports = { SURUM_ILK, SURUM_ARALIK, SURUM_ADI, surumKomutu, guncelleKomutu, surumOzet, otoGuncelleKarar, surumMetni, kenarSurum };
