// Çok projeli bildirim gelen kutusu ve oturum devamlı (--resume) proje sohbeti.
"use strict";
const { kacis } = require("../ortak/kacis");

const TUR_ETIKET = {
  sohbet: "💬 Yanıt",
  soru: "❓ Soru",
  onay: "✋ Onay",
  hata: "⚠ Hata",
};

const MOTORLAR = ["oto", "claude", "gemini", "codex", "opencode"];

function bildirimKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "bildirim", "--json"];
}

function sohbetOkuKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "sohbet", "oku", "--json"];
}

function sohbetOkunduKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "sohbet", "okundu", "--json"];
}

function sohbetGonderKomutu(kok, metin, secenek) {
  const temiz = String(metin || "").trim();
  if (!kok || !temiz) return null;
  const s = secenek && typeof secenek === "object" ? secenek : {};
  const args = ["-3.12", "-m", "yolharitasi", "--kok", kok, "sohbet", "--json"];
  const motor = String(s.motor || "").trim().toLowerCase();
  if (motor && MOTORLAR.includes(motor)) args.push("--motor", motor);
  if (s.madde && /^[A-Za-z0-9._-]+$/.test(String(s.madde))) args.push("--madde", String(s.madde));
  if (s.yeni) args.push("--yeni");
  args.push("--", "gonder", temiz);
  return args;
}

function bildirimOzet(ham) {
  try {
    const o = JSON.parse(String(ham || ""));
    if (!o || typeof o !== "object" || !Array.isArray(o.bildirimler)) return null;
    const bildirimler = o.bildirimler.filter((b) => b && typeof b === "object" && b.proje && b.kimlik);
    return {
      toplam: Number(o.toplam != null ? o.toplam : bildirimler.length) || 0,
      calisanlar: Array.isArray(o.calisanlar) ? o.calisanlar.map((x) => String(x)).filter(Boolean) : [],
      bildirimler,
    };
  } catch (e) {
    return null;
  }
}

function sohbetOzet(ham) {
  try {
    const o = JSON.parse(String(ham || ""));
    if (!o || typeof o !== "object") return null;
    return {
      oturum_id: String(o.oturum_id || ""),
      motor: String(o.motor || ""),
      model: String(o.model || ""),
      guncelleme: Number(o.guncelleme) || 0,
      okunmamis: Math.max(0, Number(o.okunmamis) || 0),
      durum: String(o.durum || "hazir"),
      son_hata: String(o.son_hata || ""),
      mesajlar: Array.isArray(o.mesajlar) ? o.mesajlar.filter((m) => m && typeof m === "object") : [],
      gunluk: Array.isArray(o.gunluk) ? o.gunluk.filter((k) => k && typeof k === "object") : [],
    };
  } catch (e) {
    return null;
  }
}

function yeniBildirimler(gorulenSet, liste, ilk) {
  const gs = gorulenSet instanceof Set ? gorulenSet : new Set();
  const bs = Array.isArray(liste) ? liste : [];
  const yeni = [];
  bs.forEach((b) => {
    const id = String((b && b.kimlik) || "");
    if (!id) return;
    if (!gs.has(id)) {
      gs.add(id);
      if (!ilk) yeni.push(b);
    }
  });
  return yeni;
}

function gelenKutusuHtml(bildirimVeri) {
  if (!bildirimVeri || typeof bildirimVeri !== "object") return "";
  const bs = Array.isArray(bildirimVeri.bildirimler) ? bildirimVeri.bildirimler : [];
  const cal = Array.isArray(bildirimVeri.calisanlar) ? bildirimVeri.calisanlar : [];
  if (!bs.length && !cal.length) return "";
  const calHtml = cal.length
    ? '<div class="sade">⏳ ' + cal.map((ad) => kacis(ad) + " düşünüyor…").join(" · ") + "</div>"
    : "";
  const kartlar = bs.slice(0, 8).map((b) => {
    const tur = String(b.tur || "soru");
    const etiket = TUR_ETIKET[tur] || "🔔 Bildirim";
    return '<button type="button" class="bkart pr" data-komut="bildirimeGit"' +
      ' data-ad="' + kacis(b.proje || "") + '"' +
      ' data-kod="' + kacis(b.kod || "") + '"' +
      ' data-tur="' + kacis(tur) + '">' +
      '<div class="bhead"><b>' + kacis(b.proje || "") + "</b> · " + kacis(etiket) + "</div>" +
      '<div class="sade">' + kacis(b.ozet || b.baslik || "") + "</div>" +
      "</button>";
  }).join("");
  const kalan = bs.length > 8 ? '<div class="sade">+' + (bs.length - 8) + " bildirim daha</div>" : "";
  return '<div class="gkutu"><div class="gbas"><b>🔔 Gelen Kutusu (' + bs.length + ")</b></div>" +
    calHtml + kartlar + kalan + "</div>";
}

// Cevabın altında: hangi iş, hangi model, ne kadar sürdü; yapamayan modelden kime devredildiği.
function zincirHtml(denemeler) {
  const ds = Array.isArray(denemeler) ? denemeler.filter((d) => d && typeof d === "object") : [];
  if (!ds.length) return "";
  return '<div class="sade">' + ds.map((d) =>
    (d.ok ? "✓ " : "✗ ") + kacis(d.is || "iş") + " · " + kacis(d.motor || "?") + "/" + kacis(d.model || "?") +
    " · " + (Number(d.sure_sn) || 0).toFixed(1) + " sn" +
    (d.ok ? "" : " · yapamadı: " + kacis(d.hata || d.hata_sinifi || "hata"))
  ).join("<br>↪ devredildi: ") + "</div>";
}

// Son model işleri (Qwen4 sınavları ve okudukları dahil); satıra tıklayınca okunan ve sonuç açılır.
function gunlukHtml(kayitlar) {
  const ks = Array.isArray(kayitlar) ? kayitlar.slice(-8).reverse() : [];
  if (!ks.length) return "";
  return '<div class="sgunluk"><h4>Model iş günlüğü</h4>' + ks.map((k) =>
    "<details><summary>" + kacis(String(k.zaman || "").slice(11, 16)) + (k.ok ? " ✓ " : " ✗ ") + kacis(k.is || "iş") +
    " · " + kacis(k.motor || "?") + (k.model ? "/" + kacis(k.model) : "") + " · " + (Number(k.sure_sn) || 0).toFixed(1) + " sn</summary>" +
    (k.okudu ? '<div class="smetin"><b>Okudu:</b> ' + kacis(k.okudu) + "</div>" : "") +
    (k.sonuc ? '<div class="smetin"><b>Sonuç:</b> ' + kacis(k.sonuc) + "</div>" : "") +
    (k.not ? '<div class="sade">' + kacis(k.not) + "</div>" : "") +
    "</details>"
  ).join("") + "</div>";
}

function sohbetBolumuHtml(sohbetVeri, projeAd, gonderiliyor) {
  const s = sohbetVeri && typeof sohbetVeri === "object"
    ? sohbetVeri
    : { oturum_id: "", motor: "", durum: "hazir", mesajlar: [] };
  const mesgul = !!gonderiliyor || (s.durum === "calisiyor" && Date.now() / 1000 - (s.guncelleme || 0) < 1800);
  const rozet = mesgul
    ? "⏳ Ajan yanıtlıyor…"
    : s.oturum_id
      ? "🔗 Aynı oturum (devam · " + (s.motor || "claude") + ")"
      : "✨ Yeni oturum";
  const mesajlar = (Array.isArray(s.mesajlar) ? s.mesajlar : []).slice(-6).map((m) => {
    const rol = m.rol === "kisi" ? "kisi" : (m.rol === "ajan" ? "ajan" : "sistem");
    const ust = rol === "kisi"
      ? "Sen"
      : rol === "ajan"
        ? "Ajan" + (m.motor ? " · " + m.motor : "") + (m.devam_edildi ? " (devam)" : "")
        : "Sistem";
    return '<div class="smesaj ' + rol + '"><div class="srol sade">' + kacis(ust) +
      '</div><div class="smetin">' + kacis(m.metin || "") + "</div>" + zincirHtml(m.denemeler) + "</div>";
  }).join("");
  const motorSec = MOTORLAR.map((m) =>
    '<option value="' + m + '"' + ((s.motor || "oto") === m ? " selected" : "") + ">" + m + "</option>"
  ).join("");
  return '<div class="ssohbet">' +
    "<h4>Proje sohbeti · " + kacis(projeAd || "Aktif") + "</h4>" +
    '<div class="sade srozet">' + kacis(rozet) + "</div>" +
    (mesajlar ? '<div class="sliste">' + mesajlar + "</div>" : "") +
    '<textarea id="yh-sohbet-girdi" data-proje="' + kacis(projeAd || "") + '" class="sgirdi" rows="2" placeholder="Bu projenin ajanına mesaj yaz (Ctrl+Enter)…"></textarea>' +
    '<div class="sbar">' +
    '<select id="yh-sohbet-motor" class="psel-sm" aria-label="Motor">' + motorSec + "</select>" +
    '<button type="button" class="ikincil sm" data-sohbet="gonder"' + (mesgul ? " disabled" : "") + ">Gönder</button>" +
    '<button type="button" class="ikincil sm" data-sohbet="yeni"' + (mesgul ? " disabled" : "") + ' title="Önceki oturumu devam ettirmeden yeni oturum başlat">Yeni oturum</button>' +
    "</div>" + gunlukHtml(s.gunluk) + "</div>";
}

module.exports = {
  bildirimKomutu,
  sohbetOkuKomutu,
  sohbetOkunduKomutu,
  sohbetGonderKomutu,
  bildirimOzet,
  sohbetOzet,
  yeniBildirimler,
  gelenKutusuHtml,
  sohbetBolumuHtml,
};
