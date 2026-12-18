// @ts-check
// Kokpit: harita.json'dan kutular ve sekmeler (F-0012, MOT-HRT-2a, EKO-KPT-7a). Düz JS, ağsız, bağımlılıksız.
// kokpitHtml(veri) saf işlevdir (DOM'a dokunmaz): node ile sınanır, sayfa ve VS Code paneli aynısını kullanır.
"use strict";

/**
 * harita.json içeriği (motor üretir; alanları serbest, burada yalnız okunur).
 * @typedef {Record<string, any>} Veri
 */

/**
 * HTML kaçışı: & < > " ' karakterleri varlığa çevrilir.
 * @param {unknown} s
 * @returns {string}
 */
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}

// Kart başlık simgeleri: satır içi SVG (dış kaynak yok, CSP), renk CSS değişkenlerinden.
var SIMGE = {
  kaldik: '<circle cx="8" cy="8" r="6.5"/><path d="M5 8.2l2 2 4-4.4"/>',
  sirada: '<path d="M2.5 4h1M2.5 8h1M2.5 12h1M6 4h8M6 8h8M6 12h8"/>',
  beklenen: '<circle cx="8" cy="8" r="6.5"/><path d="M6.2 6.2a1.9 1.9 0 1 1 2.7 1.7c-.6.3-.9.7-.9 1.3M8 11.6v.1"/>',
  sorunlar: '<path d="M8 2L1.8 13h12.4z"/><path d="M8 6.5v3M8 11.4v.1"/>',
  kosusonu: '<path d="M3 2v12M3 3h9l-2 3 2 3H3"/>',
  toplama: '<path d="M2 4.5h12M2 8h12M2 11.5h7"/><path d="M11 10l1.5 1.5L15 9"/>',
  hatalar: '<path d="M8 2L1.8 13h12.4z"/><path d="M8 6.5v3M8 11.4v.1"/>',
  bitis: '<path d="M3 14V2.5M3 3h9l-2 2.7 2 2.7H3"/>',
  gun: '<path d="M2.5 13.5v-5M6.5 13.5v-9M10.5 13.5v-6M14 13.5H1.5"/>',
  karar: '<circle cx="4" cy="3.5" r="1.6"/><circle cx="4" cy="12.5" r="1.6"/><circle cx="12" cy="6.5" r="1.6"/><path d="M4 5.1v5.8M12 8.1c0 2.4-3 2.2-8 3"/>',
  gece: '<path d="M13 9.5A5.5 5.5 0 0 1 6.5 3 5.5 5.5 0 1 0 13 9.5z"/>'
};

function simge(ad) {
  return SIMGE[ad] ? '<svg class="bs bs-' + ad + '" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">' + SIMGE[ad] + "</svg>" : "";
}

function kutu(sinif, baslik, govde) {
  return '<section class="kutu ' + sinif + '"><h3>' + simge(sinif) + esc(baslik) + "</h3>" + govde + "</section>";
}

function liste(ogeler) {
  return ogeler.length ? "<ul>" + ogeler.map(function (o) { return "<li>" + o + "</li>"; }).join("") + "</ul>" : "";
}

// Tıkla aç (MOT-HRT-3b): data-tur / data-ref; VS Code paneli notu ilgili satırda açar.
function ac(tur, ref, ic, ad) {
  return '<a href="#" class="ac" data-tur="' + esc(tur) + '" data-ref="' + esc(ref) + '" title="Notu aç">' + ic + "</a>";
}

function kod(m) {
  return ac("madde", m.kod, '<b class="kod">' + esc(m.kod) + "</b>") + " " + esc(m.baslik);
}

// Dosya bağlantısı: tık eklentiye gider, eklenti yalnız depo içindeki var olan dosyayı editörde açar.
function dosyaAc(yol, ic) {
  return '<a href="#" class="dosyaac" data-yol="' + esc(yol) + '" title="Dosyayı editörde aç">' + (ic === undefined ? esc(yol) : ic) + "</a>";
}

// Kaçışlanmış metindeki dosya yolları (uzantılı: a/b.py, x.md …) tıklanır bağlantı olur; kalan metin aynen kalır.
var DOSYA_RE = /(^|[\s(,;:'`])((?:[A-Za-z0-9_.À-ɏ-]+\/)*[A-Za-z0-9_À-ɏ-][A-Za-z0-9_.À-ɏ-]*\.(?:py|js|mjs|ts|tsx|json|jsonl|md|html|css|toml|ya?ml|txt|ps1|sh|svg|cfg|ini))(?=$|[\s),;:'`]|\.(?:\s|$))/g;
function dosyaBagla(escMetin) {
  return String(escMetin == null ? "" : escMetin).replace(DOSYA_RE, function (_, on, yol) {
    return on + '<a href="#" class="dosyaac" data-yol="' + yol + '" title="Dosyayı editörde aç">' + yol + "</a>";
  });
}

// Senden beklenen: madde adı yerine kısa açıklama (sade, yoksa temiz başlık); kod yalnız ipucunda, tık notu açar.
function aciklama(m) {
  return '<a href="#" class="ac" data-tur="madde" data-ref="' + esc(m.kod) + '" title="' + esc(m.kod) + ' notunu aç">' +
    esc(etiket(m).ad) + "</a>";
}

function kodDuz(m) {
  return '<b class="kod">' + esc(m.kod) + "</b> " + esc(m.baslik);
}

function eylem(ad, komut, etiket) {
  return '<button type="button" class="eylem" data-eylem="' + esc(ad) + '" data-komut="' + esc(komut) + '">' + esc(etiket) + "</button>";
}

function hesapGec(ad, kod, etiket, devam) {
  return '<button type="button" class="hesapgec" data-hesap="' + esc(ad) + '" data-kod="' + esc(kod) + '"' + (devam ? ' data-devam="1"' : "") + ">" + esc(etiket) + "</button>";
}

function kaldik(p, v) {
  var k = p.kaldigimiz_yer, s = p.simdi, g = "";
  if (k) {
    g += "<p>" + (k.kapandi ? "Son iş kapandı: " : "Son iş KAPANMADI: ") + kod(k) + "</p>";
    if (!k.kapandi && k.kabul) g += '<p class="sade">Kabul: ' + esc(k.kabul) + "</p>";
    if (k.kalan && k.kalan.length) g += "<p>Kalan: " + k.kalan.map(esc).join(", ") + "</p>";
  } else g += "<p>Henüz kapanan iş yok.</p>";
  if (s) g += "<p>" + (s.yapiliyor ? "Şimdi yapılıyor: " : "Şimdi: ") + kod(s) + "</p>";
  var d = p.son_devir;
  if (d && d.bayat) {
    if (d.surdur) g += '<p class="sade">Sürdür: <code>/yh ' + esc(d.surdur) + "</code></p>";
    if (d.zaman) g += '<p class="sade soluk">Eski devir kartı: ' + esc(String(d.zaman).slice(0, 10)) + "</p>";
  } else if (d && d.yaz) g += '<p class="sade">Devir: <code>' + esc(d.yaz) + "</code></p>";
  var c = p.commitlenmemis;
  if (c && c.sayi) g += '<p class="sade">Commit\'lenmemiş: ' + esc(c.sayi) + " dosya" +
    (c.sahipsiz && c.sahipsiz.length ? ", sahipsiz " + esc(c.sahipsiz.length) : "") + "</p>";
  var u = p.surucu; // koşunun çalıştığı "Canlı koşu" panelinde; burada yalnız kuyruk sorunu
  if (u && u.canli && u.bekleyen) g += '<p class="sade">Koşu bitince yazılacak ' + esc(u.bekleyen) + " not var</p>";
  if (u && u.hatali) g += '<p class="sade">Uygulanamayan yazı: ' + esc(u.hatali) + " (sorun açıldı)</p>";
  var sd = (d && d.surdur) || (s && s.kod) || (k && k.siradaki) || "";
  if (k || s || d) g += "<p>" + eylem("surdur", "/yh" + (sd ? " " + sd : ""), "Sürdür") + "</p>";
  var hl = (((v || {}).alt_serit || {}).limitler || []).filter(function (l) { return l && l.hesap; });
  if (hl.length > 1 && (k || s || d)) g += '<p class="sade">Hesapla sür: ' + hl.map(function (l) { return hesapGec(l.hesap, sd, l.hesap); }).join(" ") + "</p>";
  var dal = ((v || {}).serit || {}).dal || "";
  if (String(dal).indexOf("yh/gece-") === 0) g += '<p class="sade">Gece dalı: <code>' + esc(dal) + "</code> " + eylem("incele", dal, "İncele") + "</p>";
  return kutu("kaldik", "Nerede kaldık", g);
}

function sirada(p) {
  var l = (p.siradaki || []).slice(0, 5).map(kod);
  return kutu("sirada", "Sırada" + (l.length ? " (" + l.length + ")" : ""), l.length ? liste(l) : "<p>Sırada iş yok.</p>");
}

// Kutunun içi (başlıksız): birleşik panellerde iki kutu tek panelde alt başlıkla durur.
function govde(html) {
  return String(html).replace(/^<section[^>]*><h3>[\s\S]*?<\/h3>/, "").replace(/<\/section>$/, "");
}

// Nerede kaldık + Sırada (aynı soru: "şimdi ne var, sonra ne var") tek panel.
function durumPanel(p, v) {
  var l = (p.siradaki || []).slice(0, 5).map(kod);
  return kutu("kaldik", "Nerede kaldık, sırada ne var", govde(kaldik(p, v)) +
    "<h4>Sırada" + (l.length ? " (" + l.length + ")" : "") + "</h4>" + (l.length ? liste(l) : '<p class="sade">Sırada iş yok.</p>'));
}

// Panelden cevap (MOT-HRT-3e): düğmeler data-tur (kapi | soru), data-kod, data-yanit taşır; söz kutusu .soz.
function dugme(tur, kod, yanit, ad) {
  return '<button type="button" class="cevap" data-tur="' + esc(tur) + '" data-kod="' + esc(kod) + '" data-yanit="' +
    esc(yanit) + '">' + esc(ad) + "</button>";
}

function cevapSatiri(tur, kod, secenekler) {
  if (!kod) return "";
  var d = (secenekler || []).map(function (s) { return dugme(tur, kod, s, s); });
  if (!d.length) d.push(dugme(tur, kod, "onay", "Onayla"));
  d.push(dugme(tur, kod, "ret", "Reddet"));
  return ' <span class="cevapsatir"><input type="text" class="soz" placeholder="Sözün (isteğe bağlı)"> ' + d.join(" ") + "</span>";
}

// Claude'a sor (MOT-KOS-37e, F-0018): satırda düğme; bu tür + hedef için bitmemiş istek varsa düğme yerine durumu görünür.
function istekSatiri(v, tur, hedef) {
  if (!hedef) return "";
  var h = String(hedef).toLowerCase(), son = null, acik = null;
  ((v || {}).istekler || []).forEach(function (i) {
    if (i.tur !== tur || String(i.hedef).toLowerCase() !== h) return;
    son = i;
    if (i.durum !== "çözüldü") acik = i;
  });
  var i = acik || son, g = "";
  if (i) g += ' <span class="istekdurum sade" data-durum="' + esc(i.durum) + '">istek ' + esc(i.id) + ": " + esc(i.durum) + (i.madde ? " (" + esc(i.madde) + ")" : "") + "</span>";
  if (!acik) g += ' <button type="button" class="iste" data-tur="' + esc(tur) + '" data-hedef="' + esc(hedef) + '">' +
    (tur === "soru" ? "Öneri iste" : tur === "hata" ? "Hata için çözüm üret" : "Sorun için çözüm üret") + "</button>";
  return g;
}

function atlananSatiri(q) {
  var a = q.atlanan || [];
  if (!a.length) return "";
  var n = q.atlanan_sayi || a.length;
  return ' <div class="atlanan sade">Atlanan bağlı işler (' + n + "): " +
    a.map(function (x) { return esc(etiket(x).ad); }).join(" · ") + (n > a.length ? " …" : "") + "</div>";
}

// Soru metni panelde sade (MOT-HRT-28b): baştaki madde kodu ve kapı işaret eki ("verilirse maddeye `onay:: kisi` yazılır") düşer.
function soruTemiz(q) {
  var s = String((q && (q.soru || q.baslik)) || ""), k = String((q && q.kod) || "");
  s = s.replace(/\s*\(verilirse maddeye `onay:: kisi` yazılır\)\s*;?\s*(onaylıyor musun\?)?/g, "");
  for (var n = 0; n < 2 && k; n++) {
    if (s.indexOf(k + ": ") === 0) s = s.slice(k.length + 2);
    else if (s.indexOf(k + " ") === 0) s = s.slice(k.length + 1);
  }
  return s.trim();
}

// Karardaki cevap: "(panelden, 2026-11-28)" eki düşer.
function cevapTemiz(c) { return String(c || "").replace(/\s*\(panelden, [0-9-]+\)\s*$/, "").replace(/^ret: ret$/, "Reddedildi"); }

var HARF = "ABCDEFGH";

// Soru kartı (MOT-HRT-15b, MOT-HRT-28b): Claude sohbetindeki gibi. Soru, altında bu soruya özgü seçenekler A / B / C
// (önerilen önde, "Önerilen" etiketli), en altta "Diğer": kişi kendi cevabını yazar. Sorular tek tek (1/N gezinme).
function soruKarti(v, q, i, n, gizli) {
  var kd = esc(q.kod), is = etiket(q).ad, metin = q.soru && q.soru !== q.baslik ? soruTemiz(q) : is;
  var sec = (q.secenek || []).slice(), on = String(q.oneri || "").toLowerCase();
  sec.sort(function (a, b) { return Number(String(b).toLowerCase() === on) - Number(String(a).toLowerCase() === on); });
  var d = sec.map(function (s, j) {
    var oneri = on && String(s).toLowerCase() === on;
    return '<li><button type="button" class="cevap secenek' + (oneri ? " oneri" : "") + '" data-tur="soru" data-kod="' + kd + '" data-yanit="' + esc(s) + '">' +
      '<span class="harf">' + HARF.charAt(j) + '</span><span class="ym">' + esc(s) + "</span>" + (oneri ? '<span class="etk">Önerilen</span>' : "") + "</button></li>";
  });
  var g = '<div class="soruKart" data-kod="' + kd + '" data-i="' + i + '"' + (i || gizli ? " hidden" : "") + ">";
  if (n > 1) g += '<div class="soruNav sade"><button type="button" class="soruGez" data-yon="-1" aria-label="Önceki soru">‹</button> <span class="soruNo">' +
    (i + 1) + "/" + n + '</span> <button type="button" class="soruGez" data-yon="1" aria-label="Sonraki soru">›</button></div>';
  g += '<div class="soruMetin">' + esc(metin || is) + "</div>";
  if (is && metin.toLowerCase().indexOf(is.toLowerCase().slice(0, 30)) < 0) g += '<div class="soruIs sade">İş: ' + aciklama(q) + "</div>";
  g += '<ol class="secenekler">' + d.join("") +
    '<li class="diger"><span class="harf">' + HARF.charAt(d.length) + '</span><input type="text" class="serbest" data-kod="' + kd +
    '" placeholder="Diğer: kendi cevabını yaz" aria-label="Kendi cevabın"><button type="button" class="cevap gonder" data-tur="soru" data-kod="' + kd + '" data-yanit="">Gönder</button></li></ol>';
  g += '<div class="cevapsatir">' + istekSatiri(v, "soru", q.kod) + ' <span class="cevapdurum sade" data-kod="' + kd + '"></span></div>' + atlananSatiri(q) + "</div>";
  return g;
}

// Cevapladıkların (MOT-HRT-28a): kişi cevap verdi ama cevap maddeyi açmadı ("Bekle", "Hayır"); sayıya girmez, liste
// kapalı durur. "Cevabı değiştir" aynı soruyu açar.
function cevaplananHtml(v, l) {
  if (!l || !l.length) return "";
  return '<details class="cevaplanan"><summary class="sade">Cevapladıkların, iş bekliyor (' + l.length + ")</summary><ul>" + l.map(function (q) {
    return '<li><div>' + aciklama(q) + ' <span class="sade">→ ' + esc(cevapTemiz(q.cevap)) + "</span> " +
      '<button type="button" class="yenidenCevap" data-kod="' + esc(q.kod) + '">Cevabı değiştir</button></div>' + soruKarti(v, q, 0, 1, true) + "</li>";
  }).join("") + "</ul></details>";
}

function beklenen(p, v) {
  var k = p.kisiden || { sayi: 0, kapilar: [], sorular: [] }, o = [];
  (k.kapilar || []).forEach(function (m) {
    o.push(aciklama(m) + ' <span class="sade">(' + esc(m.neden) + ")</span>" + cevapSatiri("kapi", m.kod, []) + ' <span class="cevapdurum sade" data-kod="' + esc(m.kod) + '"></span>');
  });
  var N = (k.sorular || []).length, g = "";
  if (N) g += '<div class="sorular">' + k.sorular.map(function (q, i) { return soruKarti(v, q, i, N); }).join("") + "</div>";
  (k.onden || []).forEach(function (m) {
    o.push("Önceden: " + aciklama(m) + ' <span class="sade">(' + esc(m.neden) + "; " + esc(m.bekleme) + ")</span> " + esc(soruTemiz(m)) +
      (m.oneri ? " · öneri: " + esc(m.oneri) : "") + cevapSatiri("onden", m.kod, []) + ' <span class="cevapdurum sade" data-kod="' + esc(m.kod) + '"></span>' + atlananSatiri(m));
  });
  if (o.length) g += liste(o);
  g += cevaplananHtml(v, k.cevaplanan);
  return kutu("beklenen", "Senden beklenen (" + (k.sayi || 0) + ")", N || o.length ? g : "<p>Senden beklenen yok.</p>" + g);
}

// Canlı bant (MOT-HRT-28c): kokpitin en üstünde, çalışan ajanın işi, süresi, adım sayısı ve son adımları; eklenti her
// adımda yeniler. Koşu durunca neden durduğu (son çıkış) görünür. c: eklentinin canliDurum'u; yoksa panodaki sürücü.
function sure(sn) {
  sn = Math.max(0, Math.floor(Number(sn) || 0));
  var d = Math.floor(sn / 60), s = sn % 60;
  return d >= 60 ? Math.floor(d / 60) + " sa " + (d % 60) + " dk" : d ? d + " dk " + s + " sn" : s + " sn";
}

// Duraklat ve Devam et (MOT-HRT-37d): c.duraklatilan = eklentinin okuduğu işaretler [{id, kod}]. Duraklatıldı durumunda bant
// Devam et düğmesini ve (birden çok hesap kuruluysa) "Hesapla devam et" seçicisini gösterir; v: panonun tamamı (hesap listesi için).
function devamHesaplari(v) {
  var a = (v || {}).alt_serit || {};
  var h = (a.hesaplar || []).filter(function (x) { return x && x.etiket && x.kurulu !== false; }).map(function (x) { return x.etiket; });
  if (!h.length) h = (a.limitler || []).filter(function (l) { return l && l.hesap; }).map(function (l) { return l.hesap; });
  return h;
}

// Yenile (MOT-HRT-38): haritayı diskten yeniden üretip son hâli çizer; VS Code dışında sayfayı yeniden yükler.
var YENILE = ' <button type="button" class="yenile" data-ikon="1" title="Haritayı yeniden üretir ve son hâli gösterir" aria-label="Yenile">↻</button>';

// Canlı bant düzeni: üst satır (durum noktası, başlık, düğmeler sağda), altında sayaç çipleri, en altta adımlar.
function bantUst(nokta, baslik, dugmeler) {
  return '<div class="cb-ust"><span class="nabiz' + (nokta ? "" : " sonuk") + '" aria-hidden="true"></span><div class="cb-baslik">' + baslik + "</div>" +
    '<div class="cb-dugmeler">' + dugmeler + YENILE + "</div></div>";
}
function cip(ic, sinif, baslik) {
  return '<span class="cip' + (sinif ? " " + sinif : "") + '"' + (baslik ? ' title="' + esc(baslik) + '"' : "") + ">" + ic + "</span>";
}
function zamanSn(z) { var t = Date.parse(String(z || "")); return isNaN(t) ? 0 : t / 1000; }
function saatYaz(z) { var t = Date.parse(String(z || "")); if (isNaN(t)) return ""; var d = new Date(t); return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2); }
// Koşu sayaçları (eklentinin kosOzeti'nden): biten iş, açılan iş, soru, süre. canli: süre canlı sayar.
// Laptopta başlat: açık uzak makine varsa (serit.makineler) düğme; motor boşta, çakışmasız işi seçip makineye ayırır.
function uzakDugme(v) {
  var ek = ((v || {}).serit || {}).ekip;
  if (ek) return ekipDugmeleri(ek);
  var mk = (((v || {}).serit || {}).makineler || [])[0];
  if (!mk) return "";
  var ad = mk === "laptop" ? "Laptopta başlat" : esc(mk) + " makinesinde başlat";
  return '<button type="button" class="uzakbaslat" data-makine="' + esc(mk) + '" title="Boşta, çakışmasız ilk işi koşunun ' + esc(mk) +
    ' yuvasında başlatır; iş o makineye ayrılır, yerel ajan almaz">💻 ' + ad + "</button>";
}
// Ekip kipi (K-0323): her eş makine için "orada başlat" düğmesi; istek GitHub üstünden gider, makine dakikada bir bakar.
function ekipAdi(mk) { return mk === "laptop" ? "Laptopta" : mk === "ana" ? "Ana bilgisayarda" : esc(mk) + " makinesinde"; }
function ekipDugmeleri(ek) {
  return (ek.esler || []).map(function (e) {
    var durum = e.kosu && e.bekliyor ? "koşu açık, boşta: " + esc(e.bekliyor) : e.kosu ? "koşu çalışıyor" : e.acik ? "açık, koşu yok" : "kapalı görünüyor (açılınca başlar)";
    var son = e.zaman ? " · son sinyal " + saatYaz(e.zaman) : "";
    return '<button type="button" class="uzakbaslat" data-makine="' + esc(e.makine) + '"' + (e.kosu ? " disabled" : "") +
      ' title="' + esc(e.makine) + ": " + durum + son + '. GitHub üstünden başlatma isteği gider; eş makine işleri sahiplik ve sıra zinciriyle ayrı alır">' +
      (!e.acik ? "⚪ " : e.kosu && e.bekliyor ? "🟡 " : "🟢 ") + ekipAdi(e.makine) + (e.kosu && e.bekliyor ? " boşta (" + esc(e.bekliyor) + ")" : e.kosu ? " çalışıyor" : " başlat") + "</button>";
  }).join("");
}
function uzakCipleri(uzak, simdi) {
  return (uzak || []).map(function (y) {
    var sr = y.baslangic && simdi ? ' · <span class="bsure" data-bas="' + Number(y.baslangic) + '">' + sure(simdi - y.baslangic) + "</span>" : "";
    return cip("💻 " + esc(y.makine) + ": " + ac("madde", y.kod, "<b>" + esc(y.kod) + "</b>") + sr, "uzak", y.makine + " makinesinde yürüyen iş");
  }).join("");
}
var UZAK_DURUM = '<div class="uzakdurum sade" role="status"></div>';
// Vekil (bu makinede kişi düzeyi): kapalıysa "Vekili aç" düğmesi (`yh vekil ac`), açıksa küçük işaret; bilinmiyorsa yok.
function vekilDugme(c) {
  var vk = (c || {}).vekil;
  if (vk === false) return ' <button type="button" class="vekilac" title="yh vekil ac: kritik olmayan bekleyen sorular önerilen seçenekle cevaplanır (bu makinede)">🤝 Vekili aç</button>';
  if (vk === true) return ' <span class="cip vekilacik" title="Vekil açık: kritik olmayan sorular önerilen seçenekle cevaplanır">🤝 vekil açık</span>';
  return "";
}

function kosuCipleri(k, canli, simdi, v, uzak) {
  if (!k) return uzak && uzak.length ? '<div class="cb-sayac">' + uzakCipleri(uzak, simdi) + "</div>" : "";
  var kod = {};
  ((v || {}).yol || []).forEach(function (m) { kod[String(m.kod).toLowerCase()] = m.kod; });
  var biten = (k.biten || []).map(function (id) { return kod[id] || id.toUpperCase(); });
  var bas = zamanSn(k.baslangic), bit = zamanSn(k.bitis);
  var l = [cip("✓ <b>" + biten.length + "</b> iş bitti", biten.length ? "ok" : "", biten.length ? "Biten: " + biten.join(", ") : "Bu koşuda henüz biten iş yok")];
  if (k.yeni) l.push(cip("+ <b>" + k.yeni + "</b> yeni iş", "", "Koşu sırasında açılan iş (bulgu, bölünme, sorun çözümü)"));
  if (k.soru) l.push(cip("? <b>" + k.soru + "</b> soru", "soru", "Koşu sırasında sana sorulan"));
  if (bas && canli && simdi) l.push(cip('⏱ <span class="bsure" data-bas="' + bas + '">' + sure(simdi - bas) + "</span>", "", "Koşu " + saatYaz(k.baslangic) + "'de başladı"));
  else if (bas && bit) l.push(cip("⏱ " + saatYaz(k.baslangic) + "–" + saatYaz(k.bitis) + " · " + sure(bit - bas), "", "Son koşunun süresi"));
  return '<div class="cb-sayac">' + (canli ? "" : '<span class="sade">Son koşu:</span> ') + l.join("") + uzakCipleri(uzak, simdi) + "</div>";
}

// Koşu zaman çizelgesi (MOT-HRT-50a): "Bu koşuda ne oldu" açılır listesi, en yeni üstte. Bant her adımda yeniden
// çizildiği için kişinin açtığı liste CIZELGE_ACIK ile açık kalır.
var CIZELGE_ACIK = false;
if (typeof document !== "undefined") document.addEventListener("toggle", function (e) {
  var t = /** @type {any} */ (e.target);
  if (t && t.classList && t.classList.contains("cb-cizelge")) CIZELGE_ACIK = !!t.open;
}, true);
function cizelgeHtml(k, v) {
  var l = (k && k.olaylar) || [];
  if (!l.length) return "";
  var kod = {};
  ((v || {}).yol || []).forEach(function (m) { kod[String(m.kod).toLowerCase()] = m.kod; });
  var satir = l.slice().reverse().map(function (o) {
    var ad = o.id ? kod[o.id] || String(o.id).toUpperCase() : "";
    return '<li><span class="saat">' + esc(o.saat) + "</span> " + esc(o.ad) + (ad ? " · " + ac("madde", ad, "<b>" + esc(ad) + "</b>") : "") +
      (o.yuva ? ' <span class="sade">· yuva ' + Number(o.yuva) + "</span>" : "") + "</li>";
  }).join("");
  return '<details class="cb-cizelge"' + (CIZELGE_ACIK ? " open" : "") + "><summary>Bu koşuda ne oldu (" + l.length + ")</summary>" +
    '<ol class="cb-olay" style="list-style:none;margin:4px 0 0;padding:0;font-size:12.5px">' + satir + "</ol></details>";
}

function duraklatBantHtml(kod, kip, v, c) {
  var hs = devamHesaplari(v);
  var gec = hs.length > 1 ? '<p class="sade">Hesapla devam et: ' + hs.map(function (h) { return hesapGec(h, kod, h, true); }).join(" ") + "</p>" : "";
  return '<section class="canlibant duraklatildi">' + bantUst(false, "<b>" + kip + " duraklatıldı:</b> " + ac("madde", kod, '<b class="kod">' + esc(kod) + "</b>"),
    '<button type="button" class="devam" data-kod="' + esc(kod) + '" data-vurgu="birincil" title="Duraklatmayı kaldırır; ara kayıttan sürer">▶ Devam et</button>' + vekilDugme(c)) +
    kosuCipleri((c || {}).kosu, true, Date.now() / 1000, v) +
    '<div class="cb-bilgi sade">İlerleme ara kayda yazıldı; başka iş yapılmıyor. Devam edince kaldığı yerden sürer.</div>' + gec + cizelgeHtml((c || {}).kosu, v) + "</section>";
}

// Bekleme bildirimi: ajanın son aracı başladı, sonucu gelmedi (test, lint, uzun komut). Bu sürede yeni adım yazılmaz;
// kişi koşunun durduğunu sanmasın diye ne beklendiği ve geçen süre canlı görünür (.bsure saniyede bir yenilenir).
var BEKLEME_ESIK = 8; // sn: bundan kısa araç bildirim çıkarmaz
var TEST_DESEN = /test|unittest|pytest|ruff|mypy|tsc|lint|eslint|denetim|doğrula|dogrula/i;
function beklemeHtml(c, simdi) {
  var bas = Number(c && c.aracZaman) || 0;
  if (!bas || !simdi || Number(c.aracBitti) >= bas || simdi - bas < BEKLEME_ESIK) return "";
  var ne = String(c.aracAyrinti || ""), test = TEST_DESEN.test(c.arac + " " + ne);
  var ad = test ? "Test çalışıyor" : (c.arac === "Bash" || c.arac === "PowerShell") ? "Komut çalışıyor" : esc(c.arac) + " sürüyor";
  return '<div class="bekleme' + (test ? " test" : "") + '" role="status"><span class="bkum" aria-hidden="true">⏳</span><b>' + ad + ":</b> " +
    '<span class="bsure" data-bas="' + bas + '">' + sure(simdi - bas) + "</span>" + (ne ? ' <span class="sade bne" title="' + esc(ne) + '">· ' + esc(ne.length > 70 ? ne.slice(0, 69) + "…" : ne) + "</span>" : "") +
    '<div class="sade">Bitmesi bekleniyor; bu sırada yeni adım görünmez, koşu durmadı.</div></div>';
}

// Çok ajanlı bant (MOT-HRT-49b, F-0064): c.ajanlar'ın her biri ayrı blok; ajan arasında sürücünün aşaması görünür.
// Sessizlik burada yeniden hesaplanır: donmuş koşuda dosya değişmez, eklentinin anlık sağlık değeri eskir.
var SESSIZ_ESIK = 600; // sn: eklentinin eşiğiyle aynı
function sureCip(bas, simdi) {
  return '<span class="bsure" data-bas="' + Number(bas) + '">' + sure(simdi - bas) + "</span>";
}
function takilmaHtml(sag, son, asama, simdi) {
  sag = sag || {};
  var sn = Math.max(Number(sag.sessiz) || 0, son && simdi ? Math.floor(simdi - son) : 0);
  var yok = sag.durum === "surec_yok";
  if (asama || (!yok && sag.durum !== "sessiz" && sn < SESSIZ_ESIK)) return "";
  var surec = yok || sag.pidYasiyor === false ? "süreç yaşamıyor" : sag.pidYasiyor ? "süreç yaşıyor" : "süreç durumu bilinmiyor";
  return '<div class="bekleme takildi" role="alert"><b>⚠ Takılmış olabilir:</b> ' + (sn >= 60 ? Math.floor(sn / 60) + " dk sessiz · " : "") + surec +
    " " + opDugme("denetle", "bu", "", OP_DENETLE[0], OP_DENETLE[1]) + "</div>";
}
function asamaHtml(a, simdi) {
  if (!a || !a.metin) return "";
  return '<div class="cb-asama" role="status"><b>Sürücü:</b> ' + esc(a.metin) + (a.baslangic && simdi ? " · " + sureCip(a.baslangic, simdi) : "") + "</div>";
}
function adimListesi(adimlar) {
  return (adimlar || []).slice(-6).reverse().map(function (a, i) {
    return '<li class="' + (i ? "" : "yeni") + '"><span class="saat">' + esc(a.saat) + "</span> <b>" + esc(a.arac) + "</b>" + (a.ayrinti ? " " + esc(a.ayrinti) : "") + "</li>";
  }).join("");
}
function ajanHtml(a, simdi, genel) {
  var ilkOncesi = !a.adim && !a.arac && !(a.adimlar || []).length;
  var asama = a.asama || null;
  var bilgi = [a.model ? "ajan " + esc(a.model) + (a.efor ? " · " + esc(a.efor) : "") : "",
    a.hesap ? "hesap " + esc(a.hesap) : "", a.secimNeden ? "seçim: " + esc(a.secimNeden) : "", a.makine ? "💻 " + esc(a.makine) : "",
    a.baslangic ? "başladı " + saatYaz(new Date(a.baslangic * 1000).toISOString()) + (simdi ? " · süre: " + sureCip(a.baslangic, simdi) : "") : "",
    ilkOncesi ? "" : (a.adim || 0) + " adım"].filter(Boolean).join(" · ");
  var son = a.arac ? '<div class="cb-son">son: <b>' + esc(a.arac) + "</b>" + (a.aracAyrinti ? " " + esc(a.aracAyrinti) : "") +
    (a.aracZaman && simdi ? " · " + sureCip(a.aracZaman, simdi) + " önce" : "") + "</div>" : "";
  // Sürücünün işçi nabzı (30 sn): uzun test / komutta ne sürdüğü; araç sonucu gelmese de ajan sessiz sayılmaz
  var etk = a.etkinlik ? '<div class="cb-bilgi sade">şu an: ' + esc(a.etkinlik) + "</div>" : "";
  var ad = adimListesi(a.adimlar);
  var ayniAsama = asama && genel && asama.metin === genel.metin;
  var bekle = ilkOncesi ? '<p class="sade">Adım bekleniyor… ' + esc(asama ? asama.metin : "ajan başlatıldı, ilk araç henüz gelmedi") + "</p>" : "";
  var dkl = a.kod ? ' <button type="button" class="duraklat" data-kod="' + esc(a.kod) + '" title="İşi hemen ara kayıtla bırakır; Devam et ile sürer">❚❚ Duraklat</button>' : "";
  return '<div class="cb-ajan"><div class="cb-baslik">' + ac("madde", a.kod, '<b class="kod">' + esc(a.kod) + "</b>") + ' <span class="cb-ad">' + esc(a.baslik || "") + "</span>" + dkl + "</div>" +
    '<div class="cb-bilgi sade">' + bilgi + "</div>" + (ilkOncesi || ayniAsama ? "" : asamaHtml(asama, simdi)) + son + etk +
    takilmaHtml(a.saglik, Math.max(a.baslangic || 0, a.aracZaman || 0, a.aracBitti || 0, a.nabiz || 0), asama, simdi) +
    (asama ? "" : beklemeHtml(a, simdi)) + (ad ? '<ol class="cb-adim">' + ad + "</ol>" : bekle) + "</div>";
}
function ajanlarHtml(c, simdi) {
  var l = c.ajanlar || [];
  if (l.length) return asamaHtml(c.asama, simdi) + l.map(function (a) { return ajanHtml(a, simdi, c.asama); }).join("");
  var son = Math.max(Number(c.guncelleme) || 0, Number(c.aracZaman) || 0);
  return (asamaHtml(c.asama, simdi) || '<p class="sade">Ajan yok; sürücü sıradaki işe hazırlanıyor.</p>') + takilmaHtml(c.saglik, son, c.asama, simdi);
}

// Koşu açık ama iş yürütmüyor (yeni iş / cevap ya da limit bekliyor): neden metni; yürüyorsa "".
function bostaNeden(c) {
  var a = (c || {}).asama;
  return a && (a.ad === "bosta" || a.ad === "limit") && !(c.ajanlar || []).length ? String(a.metin || "") : "";
}
function canliBantHtml(c, su, simdi, v) {
  su = su || {};
  c = c || { canli: !!su.canli, kod: su.madde || "", adim: su.adim || 0, son: su.son || "", kip: su.kip || "", adimlar: [] };
  var kip = "Koşu"; // MOT-KOS-128c: tek kip
  var dk = (c.duraklatilan || [])[0];
  if (dk && dk.kod) return duraklatBantHtml(dk.kod, kip, v, c);
  if (c.canli) {
    var bilgi = [c.model ? "ajan " + esc(c.model) + (c.efor ? " · " + esc(c.efor) : "") : "",
      c.secimNeden ? "seçim: " + esc(c.secimNeden) : "",
      c.baslangic && simdi ? 'süre: <span class="bsure" data-bas="' + Number(c.baslangic) + '">' + sure(simdi - c.baslangic) + "</span>" : "",
      (c.adim || 0) + " adım", c.son ? "son: " + esc(c.son) : ""].filter(Boolean).join(" · ");
    var dur = !c.surucu ? "" : c.durIstegi ? '<span class="durduruluyor cip" title="Eldeki iş bitince koşu duracak">Durduruluyor…</span> ' + opDugme("denetle", "bu", "", OP_DENETLE[0], OP_DENETLE[1])
      : '<button type="button" class="durdur" data-vurgu="tehlike" title="Eldeki iş bitince koşuyu durdurur; yarıda kesmez">■ Durdur</button>';
    // Kapanan işin son denetimi (ajan listesi boş) eski tek iş görünümünde kalır
    if (Array.isArray(c.ajanlar) && (c.ajanlar.length || !c.kapandi)) {
      var n = c.ajanlar.length;
      return '<section class="canlibant calisiyor" aria-live="polite">' + bantUst(true, bostaNeden(c) ? "<b>" + kip + " boşta:</b> " + esc(bostaNeden(c)) : "<b>" + kip + " çalışıyor:</b> " + (n ? n + " ajan çalışıyor" : "ajan arası"), uzakDugme(v) + dur + vekilDugme(c)) +
        UZAK_DURUM + kosuCipleri(c.kosu, true, simdi, v, c.uzak) + ajanlarHtml(c, simdi) + cizelgeHtml(c.kosu, v) + "</section>";
    }
    var ad = adimListesi(c.adimlar);
    var dkl = c.kod && !c.kapandi ? '<button type="button" class="duraklat" data-kod="' + esc(c.kod) + '" title="İşi hemen ara kayıtla bırakır; Devam et ile sürer">❚❚ Duraklat</button>' : "";
    var ne = c.kapandi ? ' <span class="sade">· iş kapandı, ajan son denetimi yapıyor</span>' : "";
    var is = c.kod ? ac("madde", c.kod, '<b class="kod">' + esc(c.kod) + "</b>") + ' <span class="cb-ad">' + esc(c.baslik || "") + "</span>" + ne : '<span class="sade">sıradaki iş seçiliyor…</span>';
    return '<section class="canlibant calisiyor" aria-live="polite">' + bantUst(true, "<b>" + kip + " çalışıyor:</b> " + is, uzakDugme(v) + dkl + dur + vekilDugme(c)) +
      UZAK_DURUM + kosuCipleri(c.kosu, true, simdi, v, c.uzak) + '<div class="cb-bilgi sade">' + bilgi + "</div>" +
      beklemeHtml(c, simdi) + (ad ? '<ol class="cb-adim">' + ad + "</ol>" : c.kapandi ? "" : '<p class="sade">Adım bekleniyor…</p>') + cizelgeHtml(c.kosu, v) + "</section>";
  }
  var sc = su.son_cikis || null, neden = sc ? String(sc.neden || "").replace(/^DUR\s+/, "") : "";
  var saat = sc && sc.zaman ? String(sc.zaman).slice(11, 16) : "";
  var bilgi2 = (neden ? "son çıkış" + (saat ? " " + esc(saat) : "") + ": " + esc(neden) : "") +
    (c.kod ? (neden ? " · " : "") + "son iş " + esc(c.kod) : "");
  return '<section class="canlibant durdu">' + bantUst(false, "<b>" + kip + " çalışmıyor</b>", uzakDugme(v) +
    '<button type="button" class="kosbaslat" data-vurgu="birincil" title="/yh-kos ile aynı: koşu ayrı süreçte başlar, sıradaki işleri yürütür; sohbete yazınca eldeki iş bitip durur">▶ Koşuyu başlat</button>' + vekilDugme(c)) +
    UZAK_DURUM + kosuCipleri(c.kosu, false, simdi, v) + (bilgi2 ? '<div class="cb-bilgi sade">' + bilgi2 + "</div>" : "") + cizelgeHtml(c.kosu, v) + "</section>";
}

// Canlı operasyon (iki bilgisayar): `yh operasyon --json` modeli (op) + bu makinenin anlık canliDurum'u (canli).
// Durum renk + simge + metinle: ✓ yeşil tamam, ◐ sarı çalışıyor, ⏸ sarı duraklatıldı, ! kırmızı hata, ? mavi bekliyor,
// ○ gri boşta. Eski / bilinmeyen veri aktif ya da başarılı gösterilmez: çevrimdışı eşin ajanları "son bilinen"dir.
var OP_DURUM = {
  calisiyor: ["◐", "Çalışıyor", "sari"], bosta: ["○", "Bağlı, iş yürütmüyor", "gri"], durduruluyor: ["◐", "Durduruluyor…", "sari"],
  duraklatiliyor: ["⏸", "Duraklatılıyor…", "sari"], duraklatildi: ["⏸", "Duraklatıldı", "sari"], durdu: ["○", "Koşu yok", "gri"],
  sorun: ["!", "Sorun var", "kirmizi"], cevrimdisi: ["!", "Çevrimdışı", "kirmizi"], bilinmiyor: ["?", "Durum bilinmiyor", "mavi"]
};
var OP_GENEL = { calisiyor: "Sistem çalışıyor", durduruluyor: "Durduruluyor", duraklatildi: "Duraklatıldı", durdu: "Durduruldu", sorun: "Sorun var" };
var OP_AJAN = {
  calisiyor: ["◐", "Çalışıyor", "sari"], duraklatiliyor: ["⏸", "Duraklatılıyor", "sari"], asama: ["◐", "Sürücüde", "sari"],
  sessiz: ["!", "Takılmış olabilir", "kirmizi"], surec_yok: ["!", "Süreç yok", "kirmizi"]
};
var OP_ESIK = 60; // sn: model bundan eskiyse "veri eski" uyarısı
var OP_FILTRE = "tum", OP_GUNLUK_TUM = false, OP_ACIK = {}, OP_MODEL = null, OP_HATA = null;
// Sayfa (harita.html) modeli ve son çekim hatasını buraya yazar; yerleşim ve bant aynısını çizer.
function opModelYap(m, h) { if (m !== undefined) OP_MODEL = m; OP_HATA = h || null; }
function opFiltreYap(f, tum) { if (f !== undefined && f !== null) OP_FILTRE = String(f); if (tum !== undefined) OP_GUNLUK_TUM = !!tum; }
if (typeof document !== "undefined") document.addEventListener("toggle", function (e) {
  var t = /** @type {any} */ (e.target), a = t && t.getAttribute ? t.getAttribute("data-acik") : "";
  if (a) OP_ACIK[a] = !!t.open;
}, true);

function opRozet(d, tablo, ek) {
  var x = (tablo || OP_DURUM)[d] || OP_DURUM.bilinmiyor;
  return '<span class="oprozet r-' + x[2] + '"><span class="opsim" aria-hidden="true">' + x[0] + "</span>" + esc(x[1]) + (ek ? " · " + ek : "") + "</span>";
}
function opOnce(sn) {
  if (sn === null || sn === undefined || isNaN(Number(sn))) return "bilinmiyor";
  sn = Math.max(0, Math.floor(Number(sn)));
  return sn < 60 ? sn + " sn önce" : sn < 3600 ? Math.floor(sn / 60) + " dk önce" : Math.floor(sn / 3600) + " sa " + Math.floor((sn % 3600) / 60) + " dk önce";
}
// "N sn önce": sayfa saniyede bir yeniler (.opyas[data-t]); yeniden çizim karşılaştırmasına girmez
function opYas(t, simdi) { return t ? '<span class="opyas" data-t="' + Number(t) + '">' + opOnce(simdi - Number(t)) + "</span>" : "bilinmiyor"; }
function opSaat(z) { var t = typeof z === "number" ? z * 1000 : Date.parse(String(z || "")); if (!t || isNaN(t)) return ""; var d = new Date(t); return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2) + ":" + ("0" + d.getSeconds()).slice(-2); }
// EKO-KPT-18: başlangıç → bitiş sha; bilinmeyen boş kalır ("?" yalnız ekranda, kayda yazılmaz).
function opAralik(a) {
  var b = a.sha_bas ? "<code>" + esc(a.sha_bas) + "</code>" : '<span class="sade">?</span>';
  var s = a.sha_son ? "<code>" + esc(a.sha_son) + "</code>" : '<span class="sade">henüz commit yok</span>';
  return b + " → " + s;
}

function opAcik(anahtar) { return OP_ACIK[anahtar] ? " open" : ""; }
function opMakineAdi(m) { return m === "ana" ? "Masaüstü" : m === "laptop" ? "Laptop" : String(m || "?"); }
// Kontrol et (denetle): sessiz ajanın süreç ağacına bakar; durmuşsa yuvayı boşaltır, takılmışsa işçiyi kapatır (sürücü
// yeniden dener), çalışıyorsa dokunmaz. Durumdan bağımsızdır, onay sormaz.
var OP_DENETLE = ["🔍 Kontrol et", "Ajan durmuş mu, takılmış mı, sessizce mi çalışıyor bakar: süreç yaşıyor mu, alt komut / test sürüyor mu, CPU harcıyor mu. " +
  "Durmuşsa yuvayı boşaltıp maddeyi kuyruğa alır; uzun süre boşta takılmışsa yalnız işçiyi kapatır (sürücü yeniden dener); çalışıyorsa dokunmaz."];
function opSorunlu(a) { return a.durum === "sessiz" || a.durum === "surec_yok"; }
function opDugme(eylem, kapsam, gordugu, ic, baslik, vurgu) {
  return '<button type="button" class="opk" data-eylem="' + esc(eylem) + '" data-kapsam="' + esc(kapsam) + '" data-gordugu="' + esc(gordugu || "") + '"' +
    (vurgu ? ' data-vurgu="' + vurgu + '"' : "") + ' title="' + esc(baslik) + '">' + ic + "</button>";
}
function opBar(yuzde) {
  if (yuzde === null || yuzde === undefined || isNaN(Number(yuzde))) return "";
  var y = Math.max(0, Math.min(100, Math.round(Number(yuzde))));
  return '<span class="opbar' + (y >= 85 ? " yuksek" : "") + '" aria-hidden="true"><i style="width:' + y + '%"></i></span>';
}
function opKaynak(o) {
  if (!o) return '<div class="opkaynak sade">CPU / RAM / GPU: ölçüm yok</div>';
  var gb = function (mb) { return (Number(mb) / 1024).toFixed(1); };
  var r = o.ram, g = (o.gpu || [])[0], l = [];
  l.push("CPU " + (o.cpu_yuzde == null ? "ölçüm yok" : "%" + Math.round(o.cpu_yuzde) + opBar(o.cpu_yuzde)));
  l.push("RAM " + (r ? gb(r.kullanilan_mb) + "/" + gb(r.toplam_mb) + " GB" + opBar(100 * r.kullanilan_mb / r.toplam_mb) : "ölçüm yok"));
  l.push("GPU " + (g ? (g.yuzde == null ? "ölçüm yok" : "%" + Math.round(g.yuzde) + opBar(g.yuzde)) : "ölçüm yok"));
  l.push("VRAM " + (g && g.toplam_mb ? gb(g.kullanilan_mb) + "/" + gb(g.toplam_mb) + " GB" + opBar(100 * g.kullanilan_mb / g.toplam_mb) : "ölçüm yok"));
  return '<div class="opkaynak">' + l.map(function (x) { return "<span>" + x + "</span>"; }).join("") + "</div>";
}
// Ajanın testi: çalışmıyorsa açıkça "Test çalışmıyor"; eşin eski motoru bilgi vermiyorsa "bilinmiyor".
function opTest(t, simdi) {
  if (!t || t.calisiyor === null || t.calisiyor === undefined) return '<span class="optest r-mavi">? Test durumu bilinmiyor</span>';
  if (!t.calisiyor) return '<span class="optest r-gri">○ Test çalışmıyor</span>';
  var ad = t.tur === "denetim" ? "Denetim" : "Test";
  return '<span class="optest r-sari" title="' + esc(t.komut || "") + '">◐ ' + ad + " çalışıyor: <b>" + esc(t.ad || "") + "</b> · " +
    '<span class="bsure" data-bas="' + Number(t.baslangic) + '">' + sure(simdi - Number(t.baslangic)) + "</span>" +
    (t.uzun ? ' <span class="r-kirmizi">! sonuç gelmedi, uzun sürüyor</span>' : "") + "</span>";
}
// Bu makinenin ajanına anlık adımlar (canliDurum): model 4 sn'de bir gelir, adımlar her araçta
function opCanliEk(a, canli) {
  var c = ((canli || {}).ajanlar || []).filter(function (x) { return String(x.kod).toLowerCase() === String(a.kod).toLowerCase(); })[0];
  if (!c) return a;
  var b = {}; Object.keys(a).forEach(function (k) { b[k] = a[k]; });
  b.adim = c.adim; b.arac = c.arac; b.ayrinti = c.aracAyrinti; b.arac_zaman = c.aracZaman; b.arac_bitti = c.aracBitti;
  if ((c.adimlar || []).length) b.adimlar_canli = c.adimlar;
  return b;
}
// Ajanın son terminal çıktısı (motor maskeler); kayıt yoksa uydurulmaz, açıkça "yok" yazılır.
function opCikti(c) {
  var l = (Array.isArray(c) ? c : []).map(String).filter(Boolean);
  if (!l.length) return '<div class="sade">Son terminal çıktısı: kayıt yok.</div>';
  return '<div class="sade">Son terminal çıktısı (gizli değerler maskeli):</div><pre class="opcikti" style="margin:2px 0;padding:4px 6px;max-height:14em;overflow:auto;font-size:11.5px;white-space:pre-wrap;word-break:break-all;background:color-mix(in srgb,var(--yh-fg) 6%,transparent);border-radius:4px">' + l.map(esc).join("\n") + "</pre>";
}
function opAjan(a, mk, simdi, canli, taze) {
  a = mk.bu ? opCanliEk(a, canli) : a;
  var anahtar = "ajan:" + mk.makine + ":" + a.kod;
  var d = taze ? opRozet(a.durum, OP_AJAN, a.durum === "sessiz" && a.sessiz_sn ? Math.floor(a.sessiz_sn / 60) + " dk sessiz" : a.durum === "asama" && a.asama ? esc(a.asama.metin) : "")
    : '<span class="oprozet r-gri"><span class="opsim">?</span>Son bilinen (veri eski)</span>';
  var bilgi = [a.yuva ? "yuva " + Number(a.yuva) : "", a.model ? esc(a.model) + (a.efor ? " · " + esc(a.efor) : "") : "",
    a.hesap ? "hesap " + esc(a.hesap) : "", a.baslangic ? "başladı " + opSaat(a.baslangic) + (taze ? " · süre " + '<span class="bsure" data-bas="' + Number(a.baslangic) + '">' + sure(simdi - a.baslangic) + "</span>" : "") : "",
    a.adim !== undefined ? Number(a.adim || 0) + " adım" : ""].filter(Boolean).join(" · ");
  var git = a.dal || a.agac || a.sha ? '<div class="opgit">⎇ <b>' + esc(a.dal || "dal bilinmiyor") + "</b>" + (a.agac ? " · ağaç " + esc(a.agac) : "") +
    (a.sha ? " · <code>" + esc(a.sha) + "</code>" : "") + "</div>" : '<div class="opgit sade">⎇ dal / ağaç bilgisi yok' + (mk.ayrinti ? "" : " (eşin nabzında ayrıntı yok)") + "</div>";
  // Araç bittiyse (bitiş ≥ başlangıç) "Şu an" denmez: ajan model düşünmesinde ya da sıradaki adımda.
  var bitti = a.arac_zaman && Number(a.arac_bitti) >= Number(a.arac_zaman);
  var su = a.arac ? '<div class="opsu">' + (bitti ? "Son araç (bitti)" : "Şu an") + ": <b>" + esc(a.arac) + "</b> " + esc(a.ayrinti || "") +
    (a.arac_zaman ? ' <span class="sade">· ' + opYas(a.arac_zaman, simdi) + "</span>" : "") + "</div>" : "";
  if (a.etkinlik && !bitti) su += '<div class="opsu sade">nabız: ' + esc(a.etkinlik) + (a.nabiz ? " · " + opYas(a.nabiz, simdi) : "") + "</div>";
  var den = taze && opSorunlu(a) && (mk.bu || mk.ayrinti) ? " " + opDugme("denetle", mk.makine, mk.durum, OP_DENETLE[0], OP_DENETLE[1]) : "";
  var hata = a.durum === "surec_yok" ? '<div class="ophata">! İşçi süreci yaşamıyor; sürücü yuvayı boşaltacak' + den + "</div>"
    : a.durum === "sessiz" ? '<div class="ophata">! ' + Math.floor((a.sessiz_sn || 0) / 60) + " dk araç / olay yok: durmuş, takılmış ya da uzun iş sürüyor olabilir" + den + "</div>" : "";
  var adimlar = (a.adimlar_canli || (a.adimlar || []).map(function (x) { return { saat: opSaat(x.saat), arac: x.arac, ayrinti: x.ayrinti }; }));
  var ad = adimlar.slice(-8).reverse().map(function (x) {
    return '<li><span class="saat">' + esc(x.saat) + "</span> <b>" + esc(x.arac) + "</b> " + esc(x.ayrinti || "") + "</li>";
  }).join("");
  var dkl = mk.bu && taze && a.kod && a.durum !== "duraklatiliyor" ? ' <button type="button" class="duraklat" data-kod="' + esc(a.kod) + '" title="Yalnız bu işi ara kayıtla bırakır; gece koşusu öteki işlerle sürer">⏸ İşi duraklat</button>' : "";
  var olay = ((mk.olaylar || []).filter(function (o) { return String(o.kod).toLowerCase() === String(a.kod).toLowerCase(); })).slice(-6).reverse();
  var ayr = '<details class="opayr" data-acik="' + esc(anahtar) + '"' + opAcik(anahtar) + "><summary>Ayrıntı</summary>" +
    '<div class="sade">Kaynak: ' + esc(a.kaynak || (mk.bu ? "bu makinenin canlı kaydı (kos_canli.json)" : "eşin nabzı")) + (a.yer ? " · yer " + esc(a.yer) : "") +
    " · SHA aralığı " + opAralik(a) +
    (a.taban ? " · taban <code>" + esc(a.taban) + "</code> → güncel <code>" + esc(a.sha || "?") + "</code>" : a.sha ? " · başlangıç SHA kaydı yok, güncel <code>" + esc(a.sha) + "</code>" : "") +
    (mk.bu ? " · son sinyal " + opYas(Math.max(a.arac_zaman || 0, a.arac_bitti || 0, a.baslangic || 0), simdi) : " · eşin son nabzı " + opYas(mk.saat, simdi)) + "</div>" +
    (a.test && a.test.komut ? '<div class="sade">Test komutu: <code>' + esc(a.test.komut) + "</code></div>" : "") +
    opCikti(a.cikti) +
    (ad ? '<div class="sade">Son adımlar (komut girdisi):</div><ol class="cb-adim">' + ad + "</ol>" : '<p class="sade">Adım kaydı yok' + (mk.bu ? "" : " (nabız adım halkasını taşımaz)") + ".</p>") +
    (olay.length ? '<div class="sade">Görev geçmişi:</div><ul class="opolay">' + olay.map(function (o) { return "<li>" + opSaat(o.zaman) + " " + esc(o.metin) + (o.ek ? " · " + esc(o.ek) : "") + "</li>"; }).join("") + "</ul>" : "") +
    "</details>";
  return '<div class="opajan a-' + esc(taze ? a.durum : "eski") + '" data-kod="' + esc(a.kod) + '"><div class="opajan-ust">' +
    ac("madde", a.kod, '<b class="kod">' + esc(a.kod) + "</b>") + ' <span class="cb-ad">' + esc(a.baslik || "") + "</span> " + d + dkl + "</div>" +
    '<div class="sade">' + bilgi + "</div>" + git + su + "<div>" + opTest(a.test, simdi) + "</div>" + hata + ayr + "</div>";
}
function opTestler(mk, simdi) {
  var t = mk.testler, g = [];
  var tt = mk.tam_test || {};
  if (tt.calisiyor) g.push('<span class="r-sari">◐ Tam test (arka plan) çalışıyor · <span class="bsure" data-bas="' + Number(tt.baslangic) + '">' + sure(simdi - Number(tt.baslangic)) + "</span>" + (tt.sha ? " · <code>" + esc(tt.sha) + "</code>" : "") + "</span>");
  if (!t) return '<div class="optestler sade">' + (g.join(" ") || "Test kaydı yok" + (mk.bu ? "" : " (eşin nabzında ayrıntı yok)")) + "</div>";
  if (t.tam) {
    var ok = t.tam.sonuc === "geçti";
    g.push('<span class="' + (ok ? "r-yesil" : "r-kirmizi") + '">' + (ok ? "✓" : "!") + " Son tam test " + esc(t.tam.sonuc) + "</span> " +
      (t.tam.test != null ? Number(t.tam.test) + " test, " + Number(t.tam.basarisiz || 0) + " başarısız" : "") + (t.tam.sha ? " · <code>" + esc(t.tam.sha) + "</code>" : "") +
      ' <span class="sade">' + opSaat(t.tam.zaman) + " · " + esc(t.tam.kapsam) + "</span>");
  } else g.push('<span class="sade">Son tam test kaydı yok</span>');
  g.push("Son PASS SHA: " + (t.gecen_sha ? "<code>" + esc(t.gecen_sha) + "</code>" : '<span class="sade">yok</span>'));
  if (t.dal) {
    var dok = t.dal.sonuc === "geçti";
    g.push('<span class="' + (dok ? "r-yesil" : "r-kirmizi") + '">' + (dok ? "✓" : "!") + " Eş dalı sınaması " + esc(t.dal.sonuc) + "</span> " + esc(t.dal.dal) +
      ' <span class="sade">' + opSaat(t.dal.zaman) + " · " + esc(t.dal.kapsam) + "</span>" + (t.dal.metin ? '<div class="sade" title="' + esc(t.dal.metin) + '">' + esc(t.dal.metin.slice(0, 160)) + "</div>" : ""));
  }
  return '<div class="optestler">' + g.map(function (x) { return "<div>" + x + "</div>"; }).join("") + "</div>";
}
function opVekil(v) {
  if (!v) return '<span class="r-mavi">? Vekil bilinmiyor</span>';
  var d = v.etkin ? '<span class="r-yesil">✓ Vekil açık</span>' : '<span class="r-gri">○ Vekil kapalı</span> <span class="sade">(' + esc(v.neden || "") + ")</span>";
  var son = v.son ? ' <span class="sade">· son işlem ' + opSaat(v.son.zaman) + (v.son.kod ? " " + esc(v.son.kod) : "") + (v.son.karar ? " (" + esc(v.son.karar) + ")" : "") + "</span>" : ' <span class="sade">· bu kayıtta işlem yok</span>';
  var h = v.hata ? ' <span class="r-kirmizi">! son hata ' + opSaat(v.hata.zaman) + ": " + esc(v.hata.metin) + "</span>" : "";
  return d + son + h;
}
// Makine kontrolleri: yalnız var olan işlem ve uyan durum. Eşte dur / duraklat / devam yeni motor ister (nabızda op).
function opMakineDugmeleri(mk) {
  var d = mk.durum, ad = mk.makine, l = [], sv = (mk.surucu || {}).var;
  if (d === "cevrimdisi") {
    if (!mk.bu) l.push(opDugme("baslat", ad, d, "▶ Başlat (açılınca)", "Eşe başlatma isteği: makine açılınca koşu başlar"));
    return l.join("");
  }
  if (!sv) l.push(opDugme("baslat", ad, d, "▶ Başlat", mk.bu ? "yh kos devret --kip gece" : "Eşe başlatma isteği (GitHub/Gitea ref); ~1 dk"));
  if (mk.bu || mk.ayrinti) {
    if (sv && (mk.ajanlar || []).some(function (a) { return a.durum !== "duraklatiliyor"; }) && d !== "durduruluyor")
      l.push(opDugme("duraklat", ad, d, "⏸ Duraklat", "Bu makinedeki çalışan işler ara kayıtla bırakılır; sürücü durur. Öteki makine etkilenmez"));
    if ((mk.duraklatilan || []).length) l.push(opDugme("devam", ad, d, "▶ Devam ettir", "Duraklatma kalkar; sürücü yoksa başlar"));
    if (sv && (d === "sorun" || d === "durduruluyor" || (mk.ajanlar || []).some(opSorunlu))) l.push(opDugme("denetle", ad, d, OP_DENETLE[0], OP_DENETLE[1]));
    if (sv && !mk.dur_istegi) l.push(opDugme("dur", ad, d, "■ Güvenli durdur", "Eldeki iş bitince durur; iş kesilmez (onay sorulur)", "tehlike"));
  }
  return l.join("");
}
function opMakine(mk, simdi, canli) {
  var taze = !!mk.acik, d = mk.durum || "bilinmiyor";
  var ajanlar = mk.ajanlar || [];
  var anahtar = "mk:" + mk.makine;
  var ust = '<div class="opmk-ust"><span class="opmk-ad">' + esc(opMakineAdi(mk.makine)) + '</span> <span class="sade">' + esc(mk.makine) + (mk.bu ? " · bu bilgisayar" : "") +
    (mk.rol ? " · " + esc(mk.rol) : "") + "</span> " + opRozet(d, null, taze && ajanlar.length ? ajanlar.length + " ajan" : "") + "</div>";
  var bag = mk.bu ? "Bağlantı: bu bilgisayar (anlık kayıt)" :
    (taze ? '<span class="r-yesil">● Çevrimiçi</span>' : '<span class="r-kirmizi">! Çevrimdışı / bağlantı yok</span>') +
    " · son nabız " + (mk.zaman ? opSaat(mk.zaman) + " (" + opYas(mk.saat, simdi) + ")" : "yok") +
    (mk.onbellek_yas_sn != null && mk.onbellek_yas_sn > 180 ? ' · <span class="r-sari">eş bilgisi ' + opOnce(mk.onbellek_yas_sn) + " alındı (ekip dinle görevi?)</span>" : "");
  var uyari = "";
  if (!taze) uyari += '<div class="opuyari r-kirmizi">! Veri eski: son nabızdan bu yana ' + opOnce(mk.yas_sn).replace(" önce", "") + " geçti. Aşağıdakiler son bilinen durumdur (" + esc((OP_DURUM[mk.son_bilinen_durum] || OP_DURUM.bilinmiyor)[1]) + "); şu an çalıştığı varsayılmaz.</div>";
  else if (!mk.bu && !mk.ayrinti) uyari += '<div class="opuyari r-mavi">? Eşin motoru eski: nabız yalnız tek görev ve adım taşıyor; dal, test, vekil bilinmiyor. Eş eşitlenince gelir.</div>';
  if (mk.giden) uyari += '<div class="opuyari r-mavi">⇢ ' + esc(mk.giden.eylem) + " isteği gönderildi " + opSaat(mk.giden.zaman) + "; eş henüz uygulamadı</div>";
  if (mk.kontrol_son) uyari += '<div class="sade">Son uzak kontrol: ' + esc(mk.kontrol_son.eylem) + " (" + esc(mk.kontrol_son.isteyen) + ") " + opSaat(mk.kontrol_son.zaman) + ": " + esc(mk.kontrol_son.sonuc) + "</div>";
  if (mk.dur_istegi) uyari += '<div class="opuyari r-sari">◐ Durdurma isteği var: eldeki iş bitince duracak; durduğu doğrulanınca "Koşu yok" yazar</div>';
  if ((mk.duraklatilan || []).length) uyari += '<div class="opuyari r-sari">⏸ Duraklatılan: ' + mk.duraklatilan.map(function (k) { return ac("madde", k, esc(k)); }).join(", ") + "</div>";
  var su = mk.surucu || {};
  var surucu = su.var ? "Sürücü: " + esc(su.kip || "?") + " kipi" + (su.pid ? " · pid " + Number(su.pid) : "") + (su.baslangic ? " · başladı " + opSaat(su.baslangic) : "") +
    (mk.asama && mk.asama.metin ? " · " + esc(mk.asama.metin) : "") + (mk.bekliyor ? ' · <span class="r-mavi">bekliyor: ' + esc(mk.bekliyor) + "</span>" : "")
    : "Sürücü yok" + (mk.son_cikis ? ' <span class="sade">· son çıkış ' + opSaat(mk.son_cikis.zaman) + ": " + esc(mk.son_cikis.neden) + "</span>" : "");
  var ajanHtml = ajanlar.length ? (taze ? "" : '<div class="sade">Son bilinen ajanlar:</div>') + ajanlar.map(function (a) { return opAjan(a, mk, simdi, canli, taze); }).join("")
    : '<div class="opbos sade">' + (taze && su.var ? "Ajan yok: " + esc((mk.asama && mk.asama.metin) || mk.bekliyor || "sürücü sıradaki işe hazırlanıyor") : taze ? "Ajan çalışmıyor" : "Son bilinen ajan yok") + "</div>";
  var ayr = '<details class="opayr" data-acik="' + esc(anahtar) + '"' + opAcik(anahtar) + "><summary>Ayrıntıları göster</summary>" +
    '<div class="sade">Kaynak: ' + (mk.bu ? "kos_canli.json, kos_dur_istegi, duraklat/, olaylar.jsonl, kisi.toml, git" : "nabız ref'i (refs/yh/nabiz/" + esc(mk.makine) + ") → ekip_esler.json") + "</div>" +
    "<div>Dal <b>" + esc(mk.dal || "bilinmiyor") + "</b>" + (mk.sha ? " · <code>" + esc(mk.sha) + "</code>" : "") + "</div>" +
    (mk.kosu && mk.kosu.baslangic ? "<div>Bu koşu " + opSaat(mk.kosu.baslangic) + "'den beri: " + (mk.kosu.biten || []).length + " iş bitti, " + Number(mk.kosu.reddedilen || 0) + " kapanış reddedildi, " + Number(mk.kosu.soru || 0) + " soru</div>" : "") +
    (mk.son_cikis ? '<div class="sade">Son sürücü çıkışı ' + opSaat(mk.son_cikis.zaman) + ": " + esc(mk.son_cikis.neden) + "</div>" : "") +
    (mk.vekil ? '<div class="sade">Vekil kapsamı: ' + esc(mk.vekil.kapsam || "") + (mk.vekil.model ? " · önerisiz soruda model " + esc(mk.vekil.model) : "") + "</div>" : "") + "</details>";
  return '<div class="opmk d-' + esc(d) + (mk.bu ? " bu" : "") + '" data-makine="' + esc(mk.makine) + '">' + ust +
    '<div class="opbag sade">' + bag + "</div>" + uyari + opKaynak(mk.olcum) + '<div class="opsatir">' + surucu + "</div>" +
    '<div class="opsatir">Vekil: ' + opVekil(mk.vekil) + "</div>" + opTestler(mk, simdi) +
    '<div class="opajanlar">' + ajanHtml + "</div>" + '<div class="opmk-dugme">' + opMakineDugmeleri(mk) + "</div>" + ayr + "</div>";
}
function opIsSatiri(x, ek) {
  return "<li>" + (x.kod ? ac("madde", x.kod, '<b class="kod">' + esc(x.kod) + "</b>") + " " : "") + esc(x.baslik || "") +
    ' <span class="sade">' + [x.oncelik ? "#" + Number(x.oncelik) : "", Array.isArray(x.makine) ? (x.makine.length ? "→ " + x.makine.map(opMakineAdi).join(" / ") : "") : x.makine ? "💻 " + esc(opMakineAdi(x.makine)) : "",
      x.ajan ? "yuva " + esc(x.ajan) : "", x.dal ? "⎇ " + esc(x.dal) : "", x.neden ? esc(x.neden) : "", x.zaman ? opSaat(x.zaman) : ""].filter(Boolean).join(" · ") + "</span>" +
    (x.cakisma && x.cakisma.length ? ' <span class="r-kirmizi">! iki makinede görüldü: ' + x.cakisma.map(esc).join(", ") + "</span>" : "") + (x.taze === false ? ' <span class="r-gri">(veri eski)</span>' : "") + (ek || "") + "</li>";
}
function opListe(baslik, l, toplam, bos) {
  return '<div class="opkol"><h4>' + esc(baslik) + " (" + Number(toplam == null ? l.length : toplam) + ")</h4>" +
    (l.length ? '<ul class="opis">' + l.map(function (x) { return opIsSatiri(x); }).join("") + "</ul>" : '<p class="sade">' + esc(bos) + "</p>") + "</div>";
}
function opKuyruk(k, simdi) {
  k = k || {};
  var test = (k.test || []).map(function (x) { return opIsSatiri(x, " " + opTest(x.test, simdi)); }).join("");
  var ust = '<div class="opkuyruk">' + opListe("Çalışan işler", k.calisan || [], null, "Çalışan iş yok") +
    '<div class="opkol"><h4>Test aşamasında (' + (k.test || []).length + ")</h4>" + (test ? '<ul class="opis">' + test + "</ul>" : '<p class="sade">Test çalışmıyor</p>') + "</div>" +
    opListe("Sırada", (k.sirada || []).slice(0, 6), k.sirada_toplam, "Sırada iş yok") + "</div>";
  var alt = [["Makine / kaynak bekleyen", k.kaynak, k.kaynak_toplam], ["Bağımlılık bekleyen", k.bagimlilik, k.bagimlilik_toplam],
    ["Onay bekleyen", k.onay, k.onay_toplam], ["Engelli", k.engelli, k.engelli_toplam], ["Başarısız (24 sa)", k.basarisiz, null],
    ["[/] ama ajanı görünmeyen", k.sahipsiz, null], ["Son tamamlanan", k.biten, null]].filter(function (x) { return (x[1] || []).length; });
  var n = alt.reduce(function (t, x) { return t + Number(x[2] == null ? x[1].length : x[2]); }, 0);
  return ust + (alt.length ? '<details class="opayr" data-acik="kuyruk"' + opAcik("kuyruk") + "><summary>Öteki kuyruklar (" + n + ")</summary>" +
    '<div class="opkuyruk">' + alt.map(function (x) { return opListe(x[0], x[1], x[2], ""); }).join("") + "</div></details>" : "");
}
var OP_FILTRELER = [["tum", "Tümü"], ["ajan", "Ajanlar"], ["test", "Testler"], ["git", "Git"], ["hata", "Hatalar"], ["kontrol", "Kontrol"]];
function opGunluk(olaylar, makineler) {
  var f = OP_FILTRELER.slice(0, 1).concat((makineler || []).map(function (m) { return ["mk:" + m.makine, opMakineAdi(m.makine)]; })).concat(OP_FILTRELER.slice(1));
  var l = (olaylar || []).slice().reverse().filter(function (o) {
    if (OP_FILTRE === "tum") return true;
    if (OP_FILTRE.indexOf("mk:") === 0) return o.makine === OP_FILTRE.slice(3);
    if (OP_FILTRE === "kontrol") return o.tur === "kontrol" || o.tur === "makine" || o.tur === "vekil";
    if (OP_FILTRE === "ajan") return o.tur === "ajan" || o.tur === "onay";
    return o.tur === OP_FILTRE;
  });
  var gor = OP_GUNLUK_TUM ? l : l.slice(0, 12);
  var sim = { ajan: "◐", test: "✓", git: "⎇", kontrol: "■", hata: "!", makine: "●", vekil: "✓", onay: "?" };
  return '<details class="opgunluk" data-acik="gunluk"' + (OP_ACIK.gunluk === false ? "" : " open") + "><summary>Canlı olay günlüğü (" + l.length + ")</summary>" +
    '<div class="opfiltre" role="group" aria-label="Günlük süzgeci">' + f.map(function (x) {
      return '<button type="button" class="opfiltre-d" data-filtre="' + esc(x[0]) + '" aria-pressed="' + (OP_FILTRE === x[0]) + '">' + esc(x[1]) + "</button>";
    }).join("") + "</div>" +
    (gor.length ? '<ol class="opolay">' + gor.map(function (o) {
      return '<li class="t-' + esc(o.tur) + '"><span class="saat">' + opSaat(o.zaman) + '</span> <span class="opsim">' + (sim[o.tur] || "·") + "</span> " +
        '<span class="sade">' + esc(opMakineAdi(o.makine)) + "</span> " + esc(o.metin) + (o.kod ? " · " + ac("madde", o.kod, "<b>" + esc(o.kod) + "</b>") : "") + (o.ek ? ' <span class="sade">· ' + esc(o.ek) + "</span>" : "") + "</li>";
    }).join("") + "</ol>" : '<p class="sade">Bu süzgeçte olay yok.</p>') +
    (l.length > 12 ? '<button type="button" class="opgunluk-tum">' + (OP_GUNLUK_TUM ? "Yalnız son 12" : "Daha eski olaylar (" + (l.length - 12) + ")") + "</button>" : "") +
    '<p class="sade">Eşin olayları nabızla gelir (son ' + 12 + "); eski motor göndermez.</p></details>";
}
function opGenelDugmeleri(op) {
  var ms = (op.makineler || []).filter(function (m) { return m.acik; }), g = op.genel || {}, l = [];
  var sv = function (m) { return (m.surucu || {}).var; };
  if (ms.some(function (m) { return !sv(m); })) l.push(opDugme("baslat", "hepsi", g.durum, "▶ Başlat", "Koşusu olmayan bütün makinelerde koşuyu başlatır", "birincil"));
  if (ms.some(function (m) { return sv(m) && (m.bu || m.ayrinti) && (m.ajanlar || []).length && m.durum !== "durduruluyor"; })) l.push(opDugme("duraklat", "hepsi", g.durum, "⏸ Duraklat", "Bütün makinelerde çalışan işler ara kayıtla bırakılır (onay sorulur)"));
  if (ms.some(function (m) { return (m.duraklatilan || []).length; })) l.push(opDugme("devam", "hepsi", g.durum, "▶ Devam ettir", "Duraklatılan işler kaldığı yerden sürer"));
  if (g.durum === "sorun" || g.durum === "durduruluyor") l.push(opDugme("denetle", "hepsi", g.durum, OP_DENETLE[0], OP_DENETLE[1]));
  if (ms.some(function (m) { return sv(m) && !m.dur_istegi && (m.bu || m.ayrinti); })) l.push(opDugme("dur", "hepsi", g.durum, "■ Tümünü durdur", "Bütün makinelerde eldeki iş bitince durur (onay sorulur)", "tehlike"));
  return l.join("");
}
// op: model (yoksa null: eski bant + "yükleniyor"); hata: {metin, son} son çekim hatası; canli: bu makinenin canliDurum'u
function operasyonHtml(op, canli, simdi, v, hata) {
  if (!op || !op.genel) {
    return '<div class="opbekle sade">' + (hata ? '<span class="r-kirmizi">! İki bilgisayar verisi alınamadı: ' + esc(hata.metin || "") + "</span>" : "İki bilgisayar verisi yükleniyor…") + "</div>" +
      canliBantHtml(canli, ((v || {}).pano || {}).surucu, simdi, v);
  }
  var g = op.genel, gd = g.durum || "durdu";
  var gx = { calisiyor: "sari", durduruluyor: "sari", duraklatildi: "sari", durdu: "gri", sorun: "kirmizi" }[gd] || "mavi";
  var yas = simdi - Number(op.saat || 0);
  var veri = '<span class="' + (hata ? "r-kirmizi" : yas > OP_ESIK ? "r-sari" : "sade") + '" title="Model: yh operasyon --json">' +
    (hata ? "! Yenilenemedi: " + esc(hata.metin || "") + " · son başarılı veri " : "Son veri ") + opSaat(op.saat) + " (" + opYas(op.saat, simdi) + ")" + (yas > OP_ESIK && !hata ? " · veri eski" : "") + "</span>";
  var cipler = [cip("💻 <b>" + g.cevrimici + "/" + g.makine + "</b> bilgisayar çevrimiçi", g.cevrimici < g.makine ? "uyar" : "ok"),
    cip("◐ <b>" + g.ajan + "</b> ajan", ""), cip("▶ <b>" + g.is + "</b> iş yürütülüyor", ""), cip("◐ <b>" + g.test + "</b> test", g.test ? "uyar" : ""),
    cip("○ <b>" + g.sirada + "</b> sırada", ""), cip("✓ <b>" + g.biten + "</b> bitti (bu koşu)", g.biten ? "ok" : ""),
    cip("! <b>" + g.basarisiz + "</b> başarısız (24 sa)", g.basarisiz ? "hata" : "")].join("");
  var uyari = (g.eski || []).length ? '<div class="opuyari r-kirmizi">! Verisi eski: ' + g.eski.map(function (m) { return esc(opMakineAdi(m)); }).join(", ") + " (çevrimdışı sayılır, aktif sayıma girmez)</div>" : "";
  if ((g.ayrintisiz || []).length) uyari += '<div class="opuyari r-mavi">? Ayrıntısız eş: ' + g.ayrintisiz.map(function (m) { return esc(opMakineAdi(m)); }).join(", ") + " (eski motor; uzaktan duraklat / durdur yok)</div>";
  var dugme = opGenelDugmeleri(op);
  return '<section class="canlibant opm g-' + esc(gd) + '" aria-live="polite">' +
    '<div class="cb-ust"><span class="nabiz' + (gd === "calisiyor" || gd === "durduruluyor" ? "" : " sonuk") + '" aria-hidden="true"></span>' +
    '<div class="cb-baslik"><b class="opbaslik">YH CANLI OPERASYON</b> <span class="oprozet r-' + gx + '"><span class="opsim">' +
    ({ calisiyor: "◐", durduruluyor: "◐", duraklatildi: "⏸", durdu: "○", sorun: "!" }[gd] || "?") + "</span>" + esc(OP_GENEL[gd] || gd) + "</span></div>" +
    '<div class="cb-dugmeler">' + dugme + YENILE + "</div></div>" +
    '<div class="cb-sayac">' + cipler + "</div>" + '<div class="opveri">' + veri + "</div>" + uyari +
    '<div class="opmakineler">' + (op.makineler || []).map(function (m) { return opMakine(m, simdi, canli); }).join("") + "</div>" +
    opKuyruk(op.kuyruk, simdi) + opGunluk(op.olaylar, op.makineler) + "</section>";
}

// Sorun özet şeridi (MOT-KOS-55): veri sorunlar.ozet; `yh sorunlar --ozet` ile aynı sayılar. Kayıt yoksa şerit yok.
function ozetSeridi(o) {
  if (!o || !o.toplam) return "";
  var yz = function (x) { return x == null ? "-" : "%" + x; };
  var sa = function (x) { return x == null ? "-" : (x < 48 ? x + " sa" : (x / 24).toFixed(1) + " gün"); };
  var dag = function (d) { var a = Object.keys(d || {}).map(function (k) { return esc(k) + " " + d[k]; }); return a.length ? a.join(", ") : "-"; };
  // Görünen satır sade; ölçüm ayrıntısı (tür, sınıf, yanlış alarm, dersli kapanış) açılır kutuda.
  return '<details class="sade ozet-serit"><summary>Şimdiye dek ' + o.toplam + " sorun: " + o.acik + " açık, " + o.kapanan + " kapandı" +
    " · bir sorun ortalama " + sa(o.kapanma_saat) + " içinde kapanıyor</summary>" +
    "tür: " + dag(o.tur) + " · sınıf: " + dag(o.sinif) + " · en uzun açık " + sa(o.en_uzun_acik_saat) +
    " · yanlış alarm " + o.yanlis_alarm + " (" + yz(o.yanlis_alarm_yuzde) + ")" +
    " · dersli kapanış " + o.dersli + " (" + yz(o.dersli_yuzde) + ")</details>";
}

// Sorun türü düz dille: kişi kimin ne yapacağını anlasın.
var SORUN_TURU = { dis: "Dış engel: senin yapman gereken", engel: "Engel: iş bekletiliyor", hata: "Hata", guvenlik: "Güvenlik" };

// Sorun başlığı sade: kimlik ve "yh kos teşhis (dış):" gibi motor ekleri düşer, ilk cümle kalır.
function sorunBaslik(b) {
  var s = String(b || "").replace(/^S-\d+\s*/, "").replace(/^yh kos( teşhis)?\s*(\([^)]*\))?\s*:?\s*/i, "").trim();
  var nokta = s.search(/[.;](\s|$)/);
  if (nokta > 20) s = s.slice(0, nokta);
  s = s.charAt(0).toUpperCase() + s.slice(1);
  return s.length > 90 ? s.slice(0, 89) + "…" : s;
}

function sorunSatiri(v, x) {
  var tur = SORUN_TURU[x.tur] || x.tur || "", m = x.madde || {}, c = x.cozum;
  var g = '<div class="sorun-ust">' + ac("sorun", x.id, "<b>" + esc(x.id) + "</b>") + " " + esc(sorunBaslik(x.baslik)) + "</div>";
  var alt = [];
  if (tur) alt.push('<span class="stur s-' + esc(x.tur) + '">' + esc(tur) + "</span>");
  if (m.kod) alt.push("bekleyen iş: " + ac("madde", m.kod, esc(m.kod)) + (m.baslik ? " " + esc(String(m.baslik).slice(0, 50)) : ""));
  if (c && c.kod && c.durum === "x") alt.push('<span class="cozuldu">çözüm işi ' + esc(c.kod) + " bitti, kapanış bekliyor</span>");
  else if (c && c.kod) alt.push("çözüm işi: " + ac("madde", c.kod, esc(c.kod)));
  return g + (alt.length ? '<div class="sade sorun-alt">' + alt.join(" · ") + "</div>" : "") + istekSatiri(v, "sorun", x.id);
}

function sorunlar(v) {
  var s = v.sorunlar || {}, acik = s.acik || [];
  var o = acik.map(function (x) { return sorunSatiri(v, x); });
  var g = ozetSeridi(s.ozet) + (o.length ? liste(o) : "<p>Açık sorun yok.</p>");
  if ((s.engellenen || []).length) g += "<p>Engellenen: " + s.engellenen.map(esc).join(", ") + "</p>";
  return kutu("sorunlar", "Sorunlar (" + acik.length + ")", g);
}

// Toplama paneli (MOT-BAS-35a, F-0027): envanter sayıları, kalem başına öneri, Onayla / Reddet (yh toplama). Envanter yoksa görünmez.
function toplamaPanel(v) {
  var t = v.toplama;
  if (!t) return "";
  var say = (t.sayilar || []).filter(function (s) { return s.sayi > 0; }).map(function (s) {
    return '<span class="tsayi" data-tur="' + esc(s.tur) + '">' + esc(s.ad) + " <b>" + Number(s.sayi) + "</b></span>";
  });
  var g = '<p class="tsayilar">' + (say.length ? say.join(" · ") : "Dağınık iş bulunmadı.") + "</p>";
  var o = (t.kalemler || []).map(function (k) {
    var ust = "<b>" + esc(k.ad) + '</b> <span class="sade">' + esc(k.tur) + (k.ozet ? " · " + esc(k.ozet) : "") + "</span>" +
      '<div>Öneri: <b class="toneri">' + esc(k.oneri_ad || k.oneri) + "</b>" + (k.neden ? ' <span class="sade">' + esc(k.neden) + "</span>" : "") + "</div>";
    if (k.karar) return ust + '<div class="tkarar sade" data-karar="' + esc(k.karar) + '">' + (k.karar === "onay" ? "Onaylandı" : "Reddedildi") +
      (k.soz ? ": " + esc(k.soz) : "") + "</div>";
    return ust + cevapSatiri("toplama", k.id, []) + ' <span class="cevapdurum sade" data-kod="' + esc(k.id) + '"></span>';
  });
  if (o.length) g += liste(o);
  var ozet = (t.kalemler || []).length ? " · " + t.bekleyen + " onay bekliyor" : "";
  return kutu("toplama", "Toplama (" + Number(t.toplam || 0) + ozet + ")", g);
}

function hatalar(v) {
  var s = v.sorunlar || {}, o = [], hepsi = [];
  var rl = s.reddedilen || [], dl = s.dersler || [];
  var ret = s.reddedilen_sayi || rl.length, ders = s.ders_sayi || dl.length;
  // Düz dil: "ret" = iş bitti denmiş ama kanıt yetmemiş, geri çevrilmiş; "ders" = bir hatadan çıkan, tekrar etmemek
  // için yazılan not (ne oldu, neden, ne yapıldı).
  rl.slice(0, 3).forEach(function (r) {
    var m = r.madde || {}, neden = String(r.neden || "").replace(/^kanıt( yetersiz)?:?\s*/i, "");
    hepsi.push('<div class="hata-ust">Geri çevrilen iş: ' + ac("madde", m.kod, '<b class="kod">' + esc(m.kod) + "</b>") + " " + esc(String(m.baslik || "").slice(0, 60)) + "</div>" +
      (neden ? '<div class="sade">Neden: kanıt yetmedi, ' + esc(neden.slice(0, 90)) + "</div>" : "") + istekSatiri(v, "hata", m.kod));
  });
  dl.slice(0, 3).forEach(function (d) {
    var b = String(d.baslik || "").replace(/^Tekrar eden sorun:\s*/i, "Tekrarlayan sorun: ");
    hepsi.push('<div class="hata-ust">Ders: ' + ac("ders", d.baslik, esc(b.length > 80 ? b.slice(0, 79) + "…" : b)) + "</div>" +
      (d.sebep ? '<div class="sade">Neden oldu: ' + esc(String(d.sebep).slice(0, 90)) + "</div>" : "") +
      (d.cozum ? '<div class="sade">Ne yapıldı: ' + esc(String(d.cozum).slice(0, 90)) + "</div>" : ""));
  });
  if (hepsi.length) o.push('<span class="sade">Kanıtı yetmeyip geri çevrilen iş: <b>' + ret + "</b> · hatadan çıkan ders: <b>" + ders + "</b> · en yeniler:</span>");
  hepsi.forEach(function (x) { o.push(x); });
  var bas = "Yolda çıkan hatalar (ret " + ret + ", ders " + ders + ")";
  return kutu("hatalar", bas, o.length ? liste(o) : "<p>Yolda çıkan hata yok.</p>");
}

// Sorunlar + Yolda çıkan hatalar (ikisi de "ne ters gitti") tek panel: önce açık sorunlar, altta geri çevrilen işler ve dersler.
function sorunPanel(v) {
  var s = v.sorunlar || {}, acik = (s.acik || []).length;
  return kutu("sorunlar", "Sorunlar ve dersler (" + acik + " açık)", govde(sorunlar(v)) +
    "<h4>Yolda çıkan hatalar ve dersler</h4>" + govde(hatalar(v)));
}

// Koşu sonu (MOT-KOS-49a): commit'lenmemiş değişiklik, açık sorun, ret ve bekleyen soru; satır tıkı işin notunu açar.
function kosuSonu(p) {
  var k = p.kosu_sonu || { sayi: 0, satirlar: [] };
  // Açık sorun ve bekleyen soru kendi panellerinde (Sorunlar ve dersler, Senden beklenen): burada tekrar yazılmaz.
  var digerde = 0, sat = (k.satirlar || []).filter(function (s) {
    var d = s.tur === "acik_sorun" || s.tur === "bekleyen_soru";
    if (d) digerde++;
    return !d;
  });
  var o = sat.map(function (s) {
    var m = s.kod ? ac("madde", s.kod, esc(s.metin)) : esc(s.metin);
    var ds = s.dosyalar || [];
    if (ds.length) { // satır açılınca dosyalar listelenir; dosya tıkı editörde açar, metin tıkı işin tanımını gösterir
      return '<details class="kdosya"><summary>' + esc(s.metin) + ' <span class="sade">' + esc(s.ne_yapmali) + "</span></summary><ul>" +
        (s.kod ? "<li>" + ac("madde", s.kod, "İşin tanımı (" + esc(s.kod) + ")") + "</li>" : "") +
        ds.map(function (y) { return "<li>" + dosyaAc(y) + "</li>"; }).join("") + "</ul></details>";
    }
    return m + ' <span class="sade">' + esc(s.ne_yapmali) + "</span>";
  });
  var dg = (k.dugmeler || []).map(function (d) {
    return '<div class="kdugme"><button type="button" class="kosdugme" data-islem="' + esc(d.ad) + '"' + (d.acik ? "" : " disabled") + ">" + esc(d.etiket) + "</button>" +
      (d.acik ? "" : ' <span class="sade kneden">' + esc(d.neden) + "</span>") + "</div>";
  }).join("");
  var not = digerde ? '<p class="sade">Açık sorunlar ve cevap bekleyen sorular kendi panellerinde (' + digerde + ").</p>" : "";
  return kutu("kosusonu", "Koşu sonu (" + o.length + ")", (dg ? '<div class="kdugmeler">' + dg + "</div>" : "") + (o.length ? liste(o) : "<p>Koşu sonunda kalan iş yok.</p>") + not);
}

function bitis(p) {
  var b = p.bitis;
  if (!b) return kutu("bitis", "Bitiş", "<p>Veri yok.</p>");
  var y = Math.max(0, Math.min(100, Number(b.yuzde) || 0));
  var R = 42, C = 2 * Math.PI * R, dolu = (C * y / 100).toFixed(1);
  var halka = '<svg class="halka" viewBox="0 0 100 100" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + y + '">' +
    '<circle class="halka-iz" cx="50" cy="50" r="' + R + '"/>' +
    '<circle class="halka-dolu" cx="50" cy="50" r="' + R + '" stroke-dasharray="' + dolu + " " + C.toFixed(1) + '" transform="rotate(-90 50 50)"/>' +
    '<text x="50" y="56" text-anchor="middle" class="halka-yazi">%' + y + "</text></svg>";
  var yan = "<p>%" + y + " (" + esc(b.biten) + " / " + esc(b.toplam) + ")</p>";
  if (b.tahmin) yan += "<p>Tahmini bitiş: " + esc(b.tahmin.metin) + "</p>";
  var g = '<div class="bitis-ust">' + halka + "<div>" + yan + "</div></div>";
  var km = b.kilometreler || [];
  if (km.length) g += '<ol class="noktalar">' + km.map(function (x) {
    var tam = x.toplam > 0 && x.biten >= x.toplam, basladi = x.biten > 0;
    var d = tam ? "tam" : basladi ? "yolda" : "bos";
    return '<li class="nokta ' + d + '"><span class="kk' + (tam ? " tam" : "") + '" aria-hidden="true">' +
      (tam ? "●" : basladi ? "◐" : "○") + "</span> " + esc(x.ad) + " " + esc(x.biten) + "/" + esc(x.toplam) + "</li>";
  }).join("") + "</ol>";
  else if (b.kilometre_onerisi && b.kilometre_onerisi.soru) g += '<p class="sade">' + esc(b.kilometre_onerisi.soru) + "</p>";
  return kutu("bitis", "Bitiş", g);
}

// Son bakışından beri (MOT-HRT-3f): ozet = {zaman, biten:[{kod,baslik}], sorun:[{id,baslik}], ders:[{baslik}]}; boşsa şerit yok.
/**
 * @param {any} o son bakış özeti
 * @returns {string}
 */
function sonBakisHtml(o) {
  if (!o) return "";
  var b = o.biten || [], s = o.sorun || [], d = o.ders || [];
  if (!b.length && !s.length && !d.length) return "";
  var g = [];
  if (b.length) g.push("<b>" + b.length + "</b> iş bitti: " + b.slice(0, 6).map(function (m) { return esc(m.kod); }).join(", ") + (b.length > 6 ? " …" : ""));
  if (s.length) g.push("<b>" + s.length + "</b> yeni sorun: " + s.slice(0, 4).map(function (x) { return esc(x.id); }).join(", "));
  if (d.length) g.push("<b>" + d.length + "</b> yeni ders: " + d.slice(0, 3).map(function (x) { return esc(x.baslik); }).join("; "));
  return '<div class="sonbak"><b>Son bakışından beri' + (o.zaman ? " (" + esc(o.zaman) + ")" : "") + ":</b> " + g.join(" · ") + "</div>";
}

// Buradan başla (MOT-HRT-4c): harita boşken ya da ilk günlerde (biten iş <= 3) komutlar ve ilk adım.
function basla(v) {
  var p = v.pano || {}, b = p.bitis || {}, biten = b.biten || 0;
  if (biten > 3) return "";
  var s = p.simdi || ((p.siradaki || [])[0]);
  var ilk = s ? "<p>İlk adım: " + kod(s) + "</p>" : "<p>İlk adım: haritaya ilk işi ekle.</p>";
  var kb = ((v.komutlar || {}).basla || []);
  var k = kb.length ? kb.map(function (x) { return [esc(x.komut), x.ne]; }) :
    [["/yh", "kaldığın yerden sürer, sıradaki adımı söyler"], ["/yh-kur", "bu projeye yh kurar"],
    ["yh ekle", "haritaya iş ekler"], ["yh goster &lt;ID&gt;", "bir işin ayrıntısını gösterir"]];
  return '<section class="basla"><h3>Buradan başla</h3>' + ilk +
    liste(k.map(function (x) { return "<code>" + x[0] + "</code> " + esc(x[1]); })) + "</section>";
}

// Okuyucuda aç (MOT-HRT-19d): karar / sorun / ders notu panel içinde okunur; VS Code'a atlamaz.
function oku(tur, ref, ic) {
  return '<a href="#" class="oku" data-tur="' + esc(tur) + '" data-ref="' + esc(ref) + '" title="Okuyucuda aç">' + ic + "</a>";
}

// Okuyucu paneli: eklentiden gelen {ok, yol, ad, md} sonucunu çizer; "Editörde aç" düğmesi notu VS Code'da açar.
// Gezinti geçmişi (MOT-HRT-19b-3): {yigin:[sonuc], i}; yeni not açınca ileri yığını silinir, Geri / İleri uçta kapalı.
function gezintiYeni() { return { yigin: [], i: -1 }; }
function gezintiBagla(g, sonuc) {
  var yigin = (g.yigin || []).slice(0, g.i + 1);
  var son = yigin[yigin.length - 1];
  if (son && sonuc && son.yol && son.yol === sonuc.yol) { yigin[yigin.length - 1] = sonuc; return { yigin: yigin, i: yigin.length - 1 }; }
  yigin.push(sonuc);
  return { yigin: yigin, i: yigin.length - 1 };
}
function gezintiGeriVar(g) { return !!g && g.i > 0; }
function gezintiIleriVar(g) { return !!g && g.i >= 0 && g.i < g.yigin.length - 1; }
function gezintiGeri(g) { return gezintiGeriVar(g) ? { yigin: g.yigin, i: g.i - 1 } : g; }
function gezintiIleri(g) { return gezintiIleriVar(g) ? { yigin: g.yigin, i: g.i + 1 } : g; }
function gezintiSonuc(g) { return g && g.i >= 0 ? g.yigin[g.i] : null; }

function okuyucuHtml(sonuc, gez) {
  var r = sonuc || {};
  var gd = gez ? '<button type="button" class="okgeri"' + (gezintiGeriVar(gez) ? "" : " disabled") + ' title="Geri">←</button>' +
    '<button type="button" class="okileri"' + (gezintiIleriVar(gez) ? "" : " disabled") + ' title="İleri">→</button>' : "";
  if (!r.ok) return '<aside class="okuyucu"><p class="sade">Not açılamadı: ' + esc(r.hata || "bilinmeyen hata") + '</p><button type="button" class="okkapat">Kapat</button></aside>';
  return '<aside class="okuyucu"><header>' + gd + '<h3>' + esc(r.ad || "") + '</h3>' +
    '<button type="button" class="editorde" data-yol="' + esc(r.yol || "") + '">Editörde aç</button>' +
    '<button type="button" class="okkapat">Kapat</button></header><div class="okgovde">' + mdCiz(r.md, r.cozum) + "</div>" + geriHtml(r.geri) + "</aside>";
}

// Geri bağlantılar (MOT-HRT-19c): bu nota bağlanan notlar; tıklayınca okuyucuda açılır.
function geriHtml(geri) {
  if (!Array.isArray(geri)) return "";
  if (!geri.length) return '<section class="geribag"><h4>Geri bağlantılar</h4><p class="sade">Bu nota bağlanan not yok.</p></section>';
  return '<section class="geribag"><h4>Geri bağlantılar (' + geri.length + ")</h4><ul>" + geri.map(function (n) {
    return '<li><a href="#" class="arasec" data-yol="' + esc(n.yol || "") + '">' + esc(n.ad || "") + "</a></li>";
  }).join("") + "</ul></section>";
}

// Not arama sonuçları (MOT-HRT-20a): {q, sonuc:[{yol, ad, ek}], kesildi}; tıklayınca okuyucuda açılır.
function araSonucHtml(r) {
  var x = r || {}, l = x.sonuc || [];
  if (!x.q) return "";
  if (!l.length) return '<div class="arasonuc sade">Notlarda bulunamadı: ' + esc(x.q) + "</div>";
  return '<div class="arasonuc"><p class="sade">' + l.length + (x.kesildi ? "+" : "") + " not" + (x.kesildi ? " (ilk " + l.length + ")" : "") + "</p><ul>" +
    l.map(function (n) {
      return '<li><a href="#" class="arasec" data-yol="' + esc(n.yol || "") + '">' + esc(n.ad || "") + "</a>" + (n.ek ? ' <span class="sade">' + esc(n.ek) + "</span>" : "") + "</li>";
    }).join("") + "</ul></div>";
}

// Küçük markdown çizici (MOT-HRT-19a): başlık, madde imi, onay kutusu, kalın, eğik, kod, [[bağ]]. Önce kaçış, sonra biçim; ham HTML geçmez.
function bagSlug(t) {
  return String(t == null ? "" : t).toLowerCase().replace(/[^a-z0-9çğıöşü]+/g, "-").replace(/^-+|-+$/g, "");
}

// cozum: yok sayılırsa bağlar çözülmüş sayılır; dizi (bilinen not adları) ya da {ad: bool} verilirse bulunmayan bağ "yok" (soluk) sınıfı alır.
function bagVarMi(ad, cozum) {
  if (!cozum) return true;
  var k = String(ad).toLowerCase();
  if (Array.isArray(cozum)) return cozum.some(function (x) { return String(x).toLowerCase() === k; });
  return Object.keys(cozum).some(function (x) { return x.toLowerCase() === k && cozum[x]; });
}

function mdSatir(t, cozum) {
  var s = esc(t);
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, function (_, ad, takma) {
    var parca = ad.split("#"), hedef = parca[0], bolum = parca.length > 1 ? parca.slice(1).join("#") : "";
    var yok = !bagVarMi(hedef, cozum);
    return '<a class="nbag' + (yok ? " yok" : "") + '" href="#" role="link" tabindex="0"' + (bolum ? ' data-bolum="' + bagSlug(bolum) + '"' : "") +
      (yok ? ' title="Not bulunamadı"' : "") + ' data-not="' + hedef + '">' + (takma || ad) + "</a>";
  });
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
  return s;
}

function mdCiz(md, cozum) {
  var satirlar = String(md == null ? "" : md).split(/\r?\n/), cikti = [], liste = false, kod = false, par = [];
  function parBit() { if (par.length) { cikti.push("<p>" + par.join(" ") + "</p>"); par = []; } }
  function listeBit() { if (liste) { cikti.push("</ul>"); liste = false; } }
  satirlar.forEach(function (ham) {
    if (/^\s*```/.test(ham)) {
      parBit(); listeBit();
      cikti.push(kod ? "</pre>" : "<pre>"); kod = !kod; return;
    }
    if (kod) { cikti.push(esc(ham) + "\n"); return; }
    var m;
    if (!ham.trim()) { parBit(); listeBit(); return; }
    if ((m = /^(#{1,6})\s+(.*)$/.exec(ham))) {
      parBit(); listeBit();
      cikti.push('<span id="b-' + bagSlug(m[2].replace(/\[\[|\]\]|[`*]/g, "")) + '"></span><h' + m[1].length + ">" + mdSatir(m[2], cozum) + "</h" + m[1].length + ">"); return;
    }
    if ((m = /^(\s*)[-*]\s+(?:\[([ xX])\]\s+)?(.*)$/.exec(ham))) {
      parBit();
      if (!liste) { cikti.push("<ul>"); liste = true; }
      var kutuIm = m[2] === undefined ? "" : (m[2] === " " ? "☐ " : "☑ ");
      cikti.push('<li style="margin-left:' + Math.min(m[1].length, 12) * 4 + 'px">' + kutuIm + mdSatir(m[3], cozum) + "</li>");
      return;
    }
    listeBit();
    par.push(mdSatir(ham.trim(), cozum));
  });
  parBit(); listeBit();
  if (kod) cikti.push("</pre>");
  return cikti.join("");
}

/**
 * Altı kutulu kokpit HTML'i; saf işlev, DOM'a dokunmaz.
 * @param {Veri} veri
 * @returns {string}
 */
function kokpitHtml(veri) {
  var v = veri || {}, p = v.pano || {};
  return '<div class="kokpit">' + basla(v) + [kaldik(p, v), sirada(p), beklenen(p, v), sorunlar(v), toplamaPanel(v), kosuSonu(p), hatalar(v), bitis(p)].join("") + "</div>";
}

// EKO-KPT-7a: altı sekme. Her işlev saf; verisi olmayan sekme boş döner ve listeye girmez.
var SEKME_EN_COK = 30;

function sekmeListe(satirlar, sayi) {
  var fazla = (sayi === undefined ? satirlar.length : sayi) - Math.min(satirlar.length, SEKME_EN_COK);
  return liste(satirlar.slice(0, SEKME_EN_COK)) + (fazla > 0 ? '<p class="sade">+ ' + fazla + " tane daha</p>" : "");
}

function sekmeKutu(baslik, bolumler) {
  // kartSar kullanılmaz: sekme zaten tam listedir, "Detaylar" düğmesi gerekmez
  return kutu("", baslik, '<div class="kgovde">' + bolumler.join("") + "</div>");
}

function sekmeBolum(ad, satirlar, sayi) {
  var n = sayi === undefined ? satirlar.length : sayi;
  return "<h4>" + esc(ad) + " (" + n + ")</h4>" + (satirlar.length ? sekmeListe(satirlar, n) : '<p class="sade">Yok.</p>');
}

function islerPanel(v) {
  var yol = v.yol || [], ustler = {};
  if (!yol.length) return "";
  yol.forEach(function (m) { if (m.ust) ustler[m.ust] = true; });
  var yaprak = yol.filter(function (m) { return !ustler[m.kod]; });
  return sekmeKutu("İş Listesi", ["/", "y", "?", "!", " "].map(function (d) {
    var l = yaprak.filter(function (m) { return durumAnahtar(m) === d; });
    return l.length ? sekmeBolum(DURUMAD[d], l.map(kod)) : "";
  }).concat('<p class="sade">Biten ve iptal edilenler yol haritasında.</p>'));
}

function depolarPanel(v) {
  var s = v.serit || {}, c = (v.pano || {}).commitlenmemis, motorlar = v.motorlar || [];
  if (!c && !s.dal) return "";
  c = c || {};
  var son = c.son_commit;
  return sekmeKutu("Git / Ortak Depolar", [
    gitSatiri(s),
    son ? '<p>Son commit: <b class="kod">' + esc(son.sha) + "</b> " + esc(son.konu) + "</p>" : '<p class="sade">Commit yok.</p>',
    sekmeBolum("Commit'lenmemiş dosyalar", (c.dosyalar || []).map(function (y) { return dosyaAc(y); }), c.sayi || 0),
    sekmeBolum("Bağlı projeler", motorlar.map(function (m) {
      return "<b>" + esc(m.ad) + '</b> <span class="sade">' + esc(m.kok) + (m.kurulu ? "" : " · " + esc(m.hata || "kurulu değil")) + "</span>";
    }))
  ]);
}

function bilgiPanel(v) {
  var k = v.kararlar || [], s = v.sorunlar || {}, d = s.dersler || [];
  if (!k.length && !d.length) return "";
  return sekmeKutu("Bilgi ve Kararlar", [
    sekmeBolum("Kararlar", k.map(function (x) {
      return ac("karar", x.id, "<b>" + esc(x.id) + "</b>") + " " + esc(String(x.soru || "").slice(0, 90)) +
        '<div class="sade">' + (x.cevap ? "Cevap: " + esc(cevapTemiz(x.cevap).slice(0, 90)) : "Cevap bekliyor") + "</div>";
    })),
    sekmeBolum("Dersler", d.map(function (x) { return ac("ders", x.baslik, esc(String(x.baslik || "").slice(0, 90))); }), s.ders_sayi || d.length)
  ]);
}

function araclarPanel(v) {
  var a = v.araclar || [];
  if (!a.length) return "";
  return sekmeKutu("Skills / MCP / Hooks", [["skill", "Skill'ler"], ["mcp", "MCP sunucuları"], ["kanca", "Kancalar (hooks)"], ["eklenti", "Eklentiler"], ["ajan", "Ajanlar"]].map(function (t) {
    return sekmeBolum(t[1], a.filter(function (x) { return x.tur === t[0]; }).map(function (x) {
      return (x.yol ? dosyaAc(x.yol, esc(x.ad)) : esc(x.ad)) + ' <span class="sade">' + (x.olay ? esc(x.olay) + " · " : "") + (x.kapsam === "proje" ? "proje" : "kullanıcı") + "</span>";
    }));
  }));
}

function modellerPanel(v) {
  var m = v.modeller || {}, k = m.kademeler || [];
  if (!k.length) return "";
  return sekmeKutu("Modeller", [liste(k.map(function (x) {
    var ek = (x.kademe === m.varsayilan ? " · varsayılan" : "") + (x.kademe === m.buyuk ? " · büyük iş" : "");
    return "<b>" + esc(x.model) + "</b> · efor " + esc(x.efor) + '<span class="sade">' + ek + "</span>";
  }))]);
}

function ayarlarPanel(v) {
  var a = v.ayarlar || [];
  if (!a.length) return "";
  return sekmeKutu("Ayarlar", [liste(a.map(function (x) { return "<b>" + esc(x.ad) + ":</b> " + esc(x.deger); }))]);
}

var YENI_SEKMELER = [["isler", islerPanel], ["depolar", depolarPanel], ["bilgi", bilgiPanel], ["araclar", araclarPanel], ["modeller", modellerPanel], ["ayarlar", ayarlarPanel]];

// Yerleşim (MOT-HRT-16a; MOT-HRT-27a: Pano / Komutlar sekmesi): tek sayfa; üst şerit, son bakış bandı, altı kart tek satır, ortada metro + sağ ayrıntı, alt şerit (sekme yok).
// BEYİN düğmesi (MOT-HRT-22b): ek kasa ayarlıysa görünür; panel iletisinden {beyin:true} gelince açılır.
var BEYIN_VAR = false;
function beyinVarYap(x) { BEYIN_VAR = !!x; }

function ustSerit(v, z) {
  var s = v.serit || {}, c = v.durum_cubugu || {}, su = s.surucu || {}, f = z || {};
  var dal = '<span class="dal" title="Git dalı">' + esc(s.dal || "") + "</span>";
  function sec(sinif, etiket, hepsi, deger, secenekler) {
    return '<select class="' + sinif + '" aria-label="' + etiket + '"><option value="">' + hepsi + "</option>" +
      secenekler.map(function (o) {
        return '<option value="' + esc(o[0]) + '"' + (o[0] === deger ? " selected" : "") + ">" + esc(o[1]) + "</option>";
      }).join("") + "</select>";
  }
  var durumlar = Object.keys(DURUMAD).map(function (k) { return [k, DURUMAD[k]]; });
  var dallar = (s.dallar || []).map(function (d) { return [d.ad, d.ad + (d.evre === "son" ? " · son evre" : "") + " (" + d.biten + "/" + d.toplam + ")"]; });
  var renk = (s.renkler || []).map(function (r) {
    return '<span class="renk r-' + esc(r.kod) + (Number(r.sayi) ? "" : " sifir") + '"><i></i>' + esc(r.ad) + " <b>" + r.sayi + "</b></span>";
  }).join("");
  var hap = '<span class="hap canlihap ' + (su.canli ? "canli" : "durdu") + '" role="button" tabindex="0" title="' + esc(su.son ? "Son adım: " + su.son + " · tıkla: son adımlar" : "Koşu · tıkla: son adımlar") + '">' + "Koşu: " + (su.canli ? "Canlı" : "Durdu") + (su.makine ? " · " + ekipAdi(su.makine) : "") + (su.madde ? " · " + esc(su.madde) : "") + (su.adim ? " · " + su.adim + " adım" : "") + "</span>";
  // Ekip kipi: öteki makinede bitmiş ama bu ağaçta henüz açık maddeler (ana dal / birleşmeyi bekleyen dallar) sayıya
  // katıldı; kaçının PR'da beklediği ayrıca yazılır (iki makinenin paneli aynı sayıyı gösterir).
  var ort = (s.ekip || {}).ortak || {};
  if (ort.pr) hap += '<span class="hap sade" title="' + esc("Birleşmeyi bekleyen dallar: " + (ort.dallar || []).join(", ")) + '">PR bekliyor ' + ort.pr + "</span>";
  var ara = '<input type="search" class="f-q" placeholder="Ara: kimlik, başlık ya da not" aria-label="Ara" value="' + esc(f.q || "") + '">';
  var kodsec = '<label class="kodsec"><input type="checkbox" class="kodsec"> Kodları göster</label>';
  return '<header class="ust">' + dal + ara + sec("f-durum", "Durum", "Tüm durumlar", f.durum || "", durumlar) +
    sec("f-dal", "Dal", "Tüm dallar", f.dal || "", dallar) +
    '<span class="renkler" aria-label="Renk anahtarı">' + renk + '</span><button type="button" class="tema" title="Açık / koyu tema">Tema</button>' + panelMenuHtml() + kodsec + (BEYIN_VAR ? '<button type="button" class="beyin" title="BEYİN: 00_INDEX.md (salt okuma)">BEYİN</button>' : "") + hap +
    (c.metin ? '<span class="sade">' + esc(c.metin) + "</span>" : "") +
    '<span class="ust-sag"><button type="button" class="hud-mod-gec" data-hedef-mod="hud" title="Varez HUD görünümüne geç">HUD</button><span class="guncel sade" title="Harita en son ne zaman yenilendi"></span>' +
    '<button type="button" class="yenile ust-yenile" title="Haritayı yeniden üretir ve son hâli gösterir (değişiklikte kendisi de yenilenir)">↻ Yenile</button></span></header>';
}

function limitHalka(ad, d) {
  var y = Math.max(0, Math.min(100, Number(d.yuzde) || 0));
  var R = 15, C = 2 * Math.PI * R, dolu = (C * y / 100).toFixed(1);
  var sinif = y >= 90 ? "kirmizi" : y >= 70 ? "sari" : "yesil";
  var sf = "";
  if (d.sifirlanma) {
    var t = new Date(d.sifirlanma * 1000);
    if (!isNaN(t.getTime())) sf = " · sıfırlanma " + t.toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  }
  return '<span class="lh ' + sinif + '" title="' + esc(ad + " %" + y + sf) + '">' +
    '<svg viewBox="0 0 40 40" role="progressbar" aria-label="' + esc(ad) + '" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + y + '">' +
    '<circle class="lh-iz" cx="20" cy="20" r="' + R + '"/>' +
    '<circle class="lh-dolu" cx="20" cy="20" r="' + R + '" stroke-dasharray="' + dolu + " " + C.toFixed(1) + '" transform="rotate(-90 20 20)"/>' +
    '<text x="20" y="23" text-anchor="middle" class="lh-yazi">' + y + "</text></svg><small>" + esc(ad) + "</small></span>";
}

function altSerit(v) {
  var a = v.alt_serit || {};
  var gunler = a.yedi_gun || [];
  var en = 1;
  gunler.forEach(function (g) { en = Math.max(en, g.biten, g.acilan, g.reddedilen || 0); });
  var gun = gunler.map(function (g) {
    var h = function (n) { return Math.round(100 * n / en); };
    return '<li class="gun" title="' + esc(g.gun) + ": " + g.biten + " biten, " + g.acilan + " açılan, " + (g.reddedilen || 0) + ' reddedilen">' +
      '<span class="cubuk"><i class="c-biten" style="height:' + h(g.biten) + '%"></i><i class="c-acilan" style="height:' + h(g.acilan) + '%"></i><i class="c-ret" style="height:' + h(g.reddedilen || 0) + '%"></i></span>' +
      "<small>" + esc(String(g.gun).slice(8)) + "</small></li>";
  }).join("");
  var topla = function (ad) { return gunler.reduce(function (t, g) { return t + (g[ad] || 0); }, 0); };
  var ozet = gunler.length ? '<p class="sade">7 günde ' + topla("biten") + " biten, " + topla("acilan") + " açılan, " + topla("reddedilen") + " reddedilen</p>" : "";
  var gor = {}, kl = (a.son_kararlar || []).filter(function (k) { // aynı soruya art arda cevap tek satır (en yenisi)
    var s = String(k.soru || ""); if (gor[s]) { gor[s].n++; return false; } gor[s] = k; k.n = 1; return true;
  });
  var kar = kl.map(function (k) {
    var soru = String(k.soru || ""), kisa = soru.length > 60 ? soru.slice(0, 59) + "…" : soru;
    var durum = k.durum || (k.cevap ? "Kabul" : "Beklemede"), rozet = durum === "Kabul" ? "kabul" : "beklemede";
    return '<li class="karar-satir" title="' + esc(soru) + '"><b>' + esc(k.id) + "</b> " + esc(kisa) + (k.n > 1 ? ' <span class="sade">×' + k.n + "</span>" : "") + ' <span class="rozet ' + rozet + '">' + esc(durum) + "</span></li>";
  }).join("");
  var r = a.gece_raporu || {};
  var gece = r.var ? (r.ozet || []).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") : '<li class="sade">Gece raporu yok.</li>';
  var lim = (a.limitler || []).map(function (l) {
    var hl = [l.bes_saat ? limitHalka("5 saat", l.bes_saat) : "", l.hafta ? limitHalka("hafta", l.hafta) : ""].join("");
    return '<li class="hesap"><b>' + esc(l.hesap) + "</b>" + hl + (l.bayat ? ' <span class="bayat">(bayat)</span>' : "") + "</li>";
  }).join("");
  var kurU = (a.kurulum_uyarilari || []).map(function (x) { return '<li class="bayat">⚠ ' + esc(x) + "</li>"; }).join("");
  function b(ad, ic, sinif, son, sim) {
    return '<section class="kutu"><h3>' + simge(sim) + ad + "</h3><ul" + (sinif ? ' class="' + sinif + '"' : "") + ">" + (ic || '<li class="sade">Yok.</li>') + "</ul>" + (son || "") + "</section>";
  }
  var geceLim = '<section class="kutu"><h3>' + simge("gece") + 'Gece raporu ve limitler</h3><ul>' + gece + '</ul><h4>Limitler</h4><ul class="limitler">' +
    (lim || '<li class="sade">Yok.</li>') + "</ul>" + (kurU ? "<h4>Kurulum</h4><ul>" + kurU + "</ul>" : "") + "</section>";
  return [["gun", b("7 günlük özet", gun, "yedi", ozet, "gun")], ["kararlar", b("Kararlar", kar, "", "", "karar")], ["gece", geceLim]];
}

// Bitiş + 7 günlük özet (ikisi de "ne kadar ilerledik") tek panel: halka ve kilometre taşları, altta son 7 gün.
function ilerlemePanel(p, v) {
  var gun = (altSerit(v)[0] || [])[1] || "";
  return kutu("bitis", "İlerleme", govde(bitis(p)) + "<h4>Son 7 gün</h4>" + govde(gun));
}

// Kart: başlık sabit, gövde kendi içinde kayar, "Detaylar" altta sabit (içerik kart dışına sızmaz).
function kartSar(k) {
  return k.replace(/<\/h3>/, '</h3><div class="kgovde">').replace(/<\/section>$/, '</div><button type="button" class="detaylar">Detaylar →</button></section>');
}

// Bilgisayarlar (EKO-KPT-3a): bu makine ve eşleri. Eş bilgisi nabızdan (serit.ekip.esler); bağlantı yoksa son bilinen
// durum ve zamanı yazılır. Veride olmayan ölçüm "ölçüm yok" görünür, sayı uydurulmaz.
function tamZaman(z) {
  var t = Date.parse(String(z || ""));
  if (isNaN(t)) return "";
  var d = new Date(t);
  return ("0" + d.getDate()).slice(-2) + "." + ("0" + (d.getMonth() + 1)).slice(-2) + " " + saatYaz(z);
}
function olcumHtml(o) {
  if (!o) return '<p class="sade">CPU / GPU / RAM: ölçüm yok</p>';
  function yuzde(x) { return x === null || x === undefined ? "ölçüm yok" : "%" + Math.round(Number(x)); }
  function gb(mb) { return (Number(mb) / 1024).toFixed(1); }
  var r = o.ram, g = o.gpu || [];
  return "<p>CPU " + yuzde(o.cpu_yuzde) + " · RAM " + (r ? gb(r.kullanilan_mb) + " / " + gb(r.toplam_mb) + " GB" : "ölçüm yok") + " · GPU " +
    (g.length ? g.map(function (x) { return esc(x.ad) + " " + yuzde(x.yuzde); }).join(", ") : "ölçüm yok") + "</p>";
}
function makineKarti(m) {
  return '<div class="makine ' + (m.acik ? "acik" : "kapali") + '" data-makine="' + esc(m.ad) + '"><h4>' + (m.acik ? "🟢 " : "⚪ ") + esc(m.ad) +
    (m.bu ? ' <span class="sade">(bu bilgisayar)</span>' : "") + "</h4>" +
    (m.acik ? "" : '<p class="sade">Bağlantı yok. Son bilinen durum' + (tamZaman(m.zaman) ? " (" + tamZaman(m.zaman) + ")" : " (zamanı bilinmiyor)") + ":</p>") +
    "<p>" + (m.kosu && m.bekliyor ? "Koşu açık, boşta: " + esc(m.bekliyor) : m.kosu ? "Koşu çalışıyor" : "Koşu yok") + (m.proje ? " · proje " + esc(m.proje) : "") +
    (m.madde ? " · görev " + ac("madde", m.madde, "<b>" + esc(m.madde) + "</b>") + (m.adim ? " · " + Number(m.adim) + " adım" : "") : "") + "</p>" +
    (m.ajanlar.length ? "<p>Ajanlar: " + m.ajanlar.map(function (a) {
      return esc(a.kod || "?") + (a.model ? " (" + esc(a.model) + ")" : "");
    }).join(", ") + "</p>" : "") +
    olcumHtml(m.olcum) +
    (m.acik && tamZaman(m.zaman) ? '<p class="sade">Son sinyal ' + tamZaman(m.zaman) + "</p>" : "") + "</div>";
}
function gitSatiri(s) {
  var ek = s.ekip || {}, o = ek.ortak;
  var es = !o ? "" : o.sayi ? " · öteki makinede biten " + Number(o.sayi) + " iş bu ağaçta henüz yok" + (o.pr ? " (" + Number(o.pr) + " tanesi dalda bekliyor)" : "")
    : " · biten işler eşit";
  var fark = typeof ek.ileride === "number" && typeof ek.geride === "number"
    ? " · uzağa göre " + ek.ileride + " commit ileride, " + ek.geride + " commit geride (son çekmeye göre)"
    : " · uzakla commit farkı: ölçüm yok";
  return '<p class="gitsenkron">Git: dal ' + esc(s.dal || "?") + fark + es + "</p>";
}
// Ekip kipi kapalıysa panel yok (boş döner). canli: eklentinin canliDurum'u (yalnız bu makinenin ajanları).
function makinelerPanel(v, canli) {
  var s = (v || {}).serit || {}, ek = s.ekip;
  if (!ek) return "";
  var su = ((v.pano || {}).surucu) || {}, c = canli || {};
  var kosu = canli ? !!c.canli : !!su.canli;
  var liste = [{ ad: ek.makine, bu: true, acik: true, kosu: kosu, proje: v.proje, madde: kosu ? c.kod || su.madde : "",
    adim: kosu ? c.adim || su.adim : 0, ajanlar: kosu ? c.ajanlar || [] : [], bekliyor: kosu ? bostaNeden(c) : "", olcum: ek.olcum, zaman: v.uretildi }]
    .concat((ek.esler || []).map(function (e) {
      return { ad: e.makine, acik: !!e.acik, kosu: !!e.kosu, bekliyor: e.bekliyor || "", proje: v.proje, madde: e.madde, adim: e.adim, ajanlar: [], olcum: e.olcum, zaman: e.zaman };
    }));
  return kutu("makinelerkutu", "Bilgisayarlar", liste.map(makineKarti).join("") + gitSatiri(s));
}

// Projeler (EKO-KPT-4a): açık proje ve bağlı motorlar (veri.motorlar) kart kart. Seçici yalnız seçilen projenin kartını
// bırakır. "Aç" ve "Harita" vscode://file bağlantısıdır (VS Code paneli de tarayıcı da açar); eklentiye ileti gerekmez.
var PROJE = ""; // seçili projenin adı; "" = tümü (yeniden çizimde kalır)
function projeSecYap(ad) { PROJE = String(ad || ""); }
function vsBag(yol, klasor) {
  var parca = [];
  String(yol).replace(/\\/g, "/").split("/").forEach(function (x) {
    if (x === "..") parca.pop();
    else if (x && x !== ".") parca.push(x);
  });
  var u = encodeURI(parca.join("/")).replace(/#/g, "%23").replace(/\?/g, "%3F");
  return "vscode://file/" + u + (klasor ? "/?windowId=_blank" : "");
}
function projeKarti(d, secili) {
  var ic = "<h4>" + esc(d.ad) + (d.bu ? ' <span class="sade">(açık proje)</span>' : "") + "</h4>";
  if (!d.kurulu) ic += '<p class="sade">' + esc(d.hata || "yh kurulu değil") + "</p>";
  else {
    var y = Math.max(0, Math.min(100, Math.trunc(Number(d.yuzde) || 0)));
    ic += "<p>%" + y + ' <progress max="100" value="' + y + '"></progress> ' + Number(d.biten || 0) + " / " + Number(d.toplam || 0) + " iş</p>" +
      "<p>" + (d.imlec ? "Sıradaki: <b>" + esc(d.imlec) + "</b> " + esc(d.imlec_baslik || "") : "Sırada iş yok") + "</p>" +
      '<p class="sade">' + (d.yarim || []).length + " yarım · " + Number(d.soru || 0) + " soru</p>";
  }
  var dugme = "";
  if (d.bu) dugme = '<button type="button" class="projeharita" title="Yol haritası paneline git">Harita</button>';
  else if (d.kok && d.hata !== "klasör yok") {
    dugme = '<a class="projeac" href="' + esc(vsBag(d.kok, true)) + '" title="Projeyi yeni VS Code penceresinde açar">Aç</a> ' +
      '<button type="button" class="kopyala" data-metin="' + esc(d.kok) + '" title="Proje klasörünün yolunu panoya kopyalar">Dosyalar: yolu kopyala</button>' +
      (d.harita ? ' <a class="projeharitaac" href="' + esc(vsBag(d.harita, false)) + '" title="O projenin yol haritasını açar">Harita</a>' : "");
  }
  return '<div class="projekart" data-proje="' + esc(d.ad) + '"' + (secili && secili !== d.ad ? " hidden" : "") + ">" + ic +
    (dugme ? '<p class="pdug">' + dugme + "</p>" : "") + "</div>";
}
// Bağlı motor yoksa panel yok (boş döner): tek projede seçilecek bir şey yoktur.
function projelerPanel(v) {
  var m = (v || {}).motorlar || [];
  if (!m.length) return "";
  var biten = 0, toplam = 0, p = v.pano || {}, su = ((v.serit || {}).dallar) || [];
  su.forEach(function (d) { biten += Number(d.biten) || 0; toplam += Number(d.toplam) || 0; });
  var sonraki = (p.siradaki || [])[0] || {};
  var yarim = (v.yol || []).filter(function (x) { return x.yarim; });
  var liste = [{ ad: v.proje || "bu proje", bu: true, kurulu: true, yuzde: toplam ? Math.floor(100 * biten / toplam) : 0, biten: biten, toplam: toplam,
    imlec: sonraki.kod, imlec_baslik: sonraki.sade || sonraki.baslik, yarim: yarim, soru: (p.kisiden || {}).sayi }].concat(m);
  var secili = liste.some(function (d) { return d.ad === PROJE; }) ? PROJE : "";
  var sec = '<select class="projesec" aria-label="Proje seç"><option value="">Tüm projeler</option>' + liste.map(function (d) {
    return '<option value="' + esc(d.ad) + '"' + (d.ad === secili ? " selected" : "") + ">" + esc(d.ad) + "</option>";
  }).join("") + "</select>";
  return kutu("projelerkutu", "Projeler", sec + liste.map(function (d) { return projeKarti(d, secili); }).join(""));
}
if (typeof document !== "undefined" && document.addEventListener) {
  document.addEventListener("change", function (e) {
    var t = /** @type {any} */ (e.target);
    if (!t || !t.classList || !t.classList.contains("projesec")) return;
    projeSecYap(t.value);
    Array.prototype.forEach.call(document.querySelectorAll(".projekart"), function (k) {
      k.hidden = !!PROJE && k.getAttribute("data-proje") !== PROJE;
    });
  });
  document.addEventListener("click", function (e) {
    var t = /** @type {Element | null} */ (e.target);
    if (!t || !t.closest || !t.closest(".projeharita")) return;
    var yol = document.querySelector('.panel[data-panel="yol"]');
    if (yol) yol.scrollIntoView({ block: "start" });
  });
}

// Genel Bakış (EKO-KPT-3b): ilerleme, aktif projeler, biten / bekleyen, engeller, son commit, son olaylar. Hepsi
// hazır veriden; ilerleme verisi (pano.bitis) yoksa panel yok (boş döner), sayı uydurulmaz.
// (Aşağıdaki Genel Bakış'tan önce: Ekosistem grafiği.)

// Ekosistem grafiği (EKO-KPT-4b): proje > dal > alan bileşik düğümleri, kenar "önce biten → bekleyen". Veri harita.json
// (yol, ayrinti.bagimli, sorunlar, motorlar). Çizim cytoscape ile yalnız VS Code panelinde; süzgeç ve görünüm kalır.
var GRAF = { durum: "acik", dal: "", secili: "", yer: {}, gorunum: null, veri: null, cy: null, izle: null };
var GRAF_DURUM = [["acik", "Açık işler"], ["etki", "Sorunlu ve etkilenen"], ["tum", "Tüm işler"]];
function grafikSec(durum, dal) {
  GRAF.durum = GRAF_DURUM.some(function (x) { return x[0] === durum; }) ? durum : "acik";
  GRAF.dal = String(dal || "");
  GRAF.gorunum = null; // süzülen küme ekrana yeniden sığdırılır
}
// Kenar yönünde (ters: geriye) ulaşılan bütün düğümler; başlangıçtakiler girmez, döngü takılmaz.
function grafikUlas(kenarlar, idler, ters) {
  var komsu = {}, gorulen = {}, sira = idler.slice(), l = [];
  kenarlar.forEach(function (k) {
    var a = ters ? k.hedef : k.kaynak;
    (komsu[a] = komsu[a] || []).push(ters ? k.kaynak : k.hedef);
  });
  idler.forEach(function (id) { gorulen[id] = true; });
  for (var i = 0; i < sira.length; i++) (komsu[sira[i]] || []).forEach(function (x) {
    if (!gorulen[x]) { gorulen[x] = true; sira.push(x); l.push(x); }
  });
  return l;
}
function grafikAg(v) {
  v = v || {};
  var dugumler = [], kenarlar = [], gorunen = {}, ay = v.ayrinti || {};
  (v.yol || []).forEach(function (m) {
    var id = String(m.kod || "").toLowerCase();
    if (!id || gorunen[id]) return;
    gorunen[id] = { id: id, kod: m.kod, baslik: m.baslik, durum: m.durum, dal: m.ana || m.alan || "", alan: m.alan || "", ust: String(m.ust || "").toLowerCase() };
    dugumler.push(gorunen[id]);
  });
  dugumler.forEach(function (d) {
    ((ay[d.kod] || {}).bagimli || []).forEach(function (b) {
      var k = String(b).toLowerCase();
      if (gorunen[k]) kenarlar.push({ kaynak: k, hedef: d.id, tur: "bagimli" });
    });
    if (gorunen[d.ust]) kenarlar.push({ kaynak: d.id, hedef: d.ust, tur: "ust" }); // üst iş, parçası bitince biter
  });
  // Sorun etkisi: açık sorunlu ya da engelli iş ve onu (zincirle) bekleyen açık işler
  var kok = {};
  ((v.sorunlar || {}).acik || []).forEach(function (s) {
    var id = String((s.madde || {}).kod || "").toLowerCase();
    if (gorunen[id]) kok[id] = true;
  });
  dugumler.forEach(function (d) { if (d.durum === "!") kok[d.id] = true; });
  var acikKenar = kenarlar.filter(function (k) { var d = gorunen[k.hedef].durum; return d !== "x" && d !== "-"; });
  Object.keys(kok).forEach(function (id) { gorunen[id].sorun = true; });
  grafikUlas(acikKenar, Object.keys(kok), false).forEach(function (id) { gorunen[id].etkilenen = true; });
  return { dugumler: dugumler, kenarlar: kenarlar };
}
// Süzülmüş cytoscape öğeleri. Yerleşim burada hesaplanır (preset): alan kutuları yan yana, kutu içinde sütun = bağımlılık derinliği.
function grafikOgeler(v) {
  var ag = grafikAg(v);
  var secilen = ag.dugumler.filter(function (d) {
    if (GRAF.dal && d.dal !== GRAF.dal) return false;
    if (GRAF.durum === "tum") return true;
    if (GRAF.durum === "etki") return !!(d.sorun || d.etkilenen);
    return d.durum !== "x" && d.durum !== "-";
  });
  var gorunen = {};
  secilen.forEach(function (d) { gorunen[d.id] = d; });
  var kenarlar = ag.kenarlar.filter(function (k) { return gorunen[k.kaynak] && gorunen[k.hedef]; });
  var onceki = {}, derin = {};
  kenarlar.forEach(function (k) { if (gorunen[k.kaynak].alan === gorunen[k.hedef].alan) (onceki[k.hedef] = onceki[k.hedef] || []).push(k.kaynak); });
  function derinlik(id) {
    if (derin[id] === undefined) {
      derin[id] = 0; // döngüde geri dönüş 0 sayılır
      derin[id] = (onceki[id] || []).reduce(function (n, x) { return Math.max(n, derinlik(x) + 1); }, 0);
    }
    return derin[id];
  }
  var alanlar = {}, sira = [];
  secilen.forEach(function (d) {
    var a = d.dal + "|" + d.alan;
    if (!alanlar[a]) { alanlar[a] = []; sira.push(a); }
    alanlar[a].push(d);
  });
  var ogeler = [], dallar = {}, x = 0, y = 0, satir = 0;
  if (secilen.length) ogeler.push({ data: { id: "p:", etiket: String((v || {}).proje || "bu proje") }, classes: "kume" });
  sira.sort().forEach(function (a) {
    var l = alanlar[a], dal = l[0].dal, alan = l[0].alan, ust = "d:" + dal;
    if (!dallar[dal]) { dallar[dal] = true; ogeler.push({ data: { id: ust, etiket: dal, parent: "p:" }, classes: "kume" }); }
    if (alan !== dal) { ust = "a:" + a; ogeler.push({ data: { id: ust, etiket: alan, parent: "d:" + dal }, classes: "kume" }); }
    var sutun = {}, bas = {}, top = 0, genis = 0, yuksek = 0;
    var yer = l.map(function (d) {
      var s = derinlik(d.id), n = sutun[s] || 0;
      sutun[s] = n + 1;
      return { d: d, s: s, n: n };
    });
    // Uzun sütun 8 satırda bölünür; sonraki derinlikler sağa kayar
    Object.keys(sutun).map(Number).sort(function (p, q) { return p - q; }).forEach(function (s) { bas[s] = top; top += Math.ceil(sutun[s] / 8); });
    yer.forEach(function (z) {
      z.px = (bas[z.s] + Math.floor(z.n / 8)) * 130; z.py = (z.n % 8) * 55;
      genis = Math.max(genis, z.px); yuksek = Math.max(yuksek, z.py);
    });
    if (x && x + genis > 1800) { x = 0; y += satir + 120; satir = 0; }
    yer.forEach(function (z) {
      var d = z.d;
      ogeler.push({
        data: { id: d.id, etiket: d.kod, kod: d.kod, parent: ust },
        position: { x: x + z.px, y: y + z.py },
        classes: [d.durum === "x" || d.durum === "-" ? "biten" : d.durum === "/" ? "suren" : d.durum === "?" ? "soru" : "",
          d.sorun ? "sorun" : d.etkilenen ? "etkilenen" : ""].join(" ").trim()
      });
    });
    x += genis + 200; satir = Math.max(satir, yuksek);
  });
  var m = (v || {}).motorlar || [];
  if (m.length && !GRAF.dal && GRAF.durum !== "etki") {
    ogeler.push({ data: { id: "m:", etiket: "Bağlı projeler" }, classes: "kume" });
    m.forEach(function (o, i) {
      ogeler.push({ data: { id: "m:" + o.ad, etiket: o.ad + (o.kurulu ? " %" + Math.trunc(Number(o.yuzde) || 0) : ""), parent: "m:" },
        position: { x: -260, y: i * 70 }, classes: "proje" });
    });
  }
  kenarlar.forEach(function (k) {
    ogeler.push({ data: { id: k.tur + ":" + k.kaynak + ">" + k.hedef, source: k.kaynak, target: k.hedef }, classes: k.tur });
  });
  return ogeler;
}
// Seçilen işin bağlıları: önce bitmesi gerekenler ve onu bekleyenler (zincirin tamamı, süzgeçten bağımsız).
function grafikBaglar(v, id) {
  var ag = grafikAg(v), gorunen = {};
  ag.dugumler.forEach(function (d) { gorunen[d.id] = d; });
  var al = function (ters) { return grafikUlas(ag.kenarlar, [id], ters).map(function (x) { return gorunen[x]; }); };
  return gorunen[id] ? { madde: gorunen[id], once: al(true), sonra: al(false) } : null;
}
function grafikBilgi(v, id) {
  var b = id && grafikBaglar(v, id);
  if (!b) return '<p class="sade">Bir düğüme tıkla: bağlı işler burada görünür.</p>';
  var parca = function (ad, l) {
    return "<h4>" + ad + " (" + l.length + ")</h4>" + liste(l.slice(0, 12).map(kod)) + (l.length > 12 ? '<p class="sade">+' + (l.length - 12) + " iş daha</p>" : "");
  };
  return "<p>" + kod(b.madde) + "</p>" + parca("Önce bitmesi gereken", b.once) + parca("Bunu bekleyen", b.sonra);
}
function grafikPanel(v) {
  if (!((v || {}).yol || []).length) return "";
  var ag = grafikAg(v), dallar = [];
  ag.dugumler.forEach(function (d) { if (dallar.indexOf(d.dal) < 0) dallar.push(d.dal); });
  if (dallar.indexOf(GRAF.dal) < 0) GRAF.dal = "";
  var secenek = function (deger, ad, secili) { return '<option value="' + esc(deger) + '"' + (deger === secili ? " selected" : "") + ">" + esc(ad) + "</option>"; };
  var sorunlu = ag.dugumler.filter(function (d) { return d.sorun; });
  var etkilenen = ag.dugumler.filter(function (d) { return d.etkilenen; }).length;
  var g = '<p><select class="grafdurum" aria-label="Grafikte gösterilen işler">' +
    GRAF_DURUM.map(function (x) { return secenek(x[0], x[1], GRAF.durum); }).join("") + "</select> " +
    '<select class="grafdal" aria-label="Grafikte gösterilen dal">' + secenek("", "Tüm dallar", GRAF.dal) +
    dallar.map(function (d) { return secenek(d, d, GRAF.dal); }).join("") + "</select> " +
    '<button type="button" class="grafsigdir" title="Grafiği ekrana sığdırır">Sığdır</button></p>' +
    "<p>Sorun etkisi: " + sorunlu.length + " sorunlu iş, onları bekleyen " + etkilenen + " iş.</p>" + liste(sorunlu.slice(0, 5).map(kod)) +
    '<div class="ekograf"><p class="sade">Grafik çizilemedi: çizim kütüphanesi bu sayfada yüklü değil.</p></div>' +
    '<div class="grafbilgi">' + grafikBilgi(v, GRAF.secili) + "</div>";
  return kutu("grafikkutu", "Ekosistem Haritası", g);
}
// cytoscape CSS değişkeni okumaz: tema renkleri çizim anında çözülür.
function grafikStil(el) {
  var s = getComputedStyle(el), al = function (ad, yoksa) { return s.getPropertyValue(ad).trim() || yoksa; };
  var yazi = al("--yh-yazi", "#888"), kenar = al("--yh-kenar", "#999"), kart = al("--yh-kart", "#ddd");
  return [
    { selector: "node", style: { label: "data(etiket)", color: yazi, "font-size": 11, "text-valign": "center", "text-halign": "center",
      shape: "round-rectangle", width: 112, height: 30, "background-color": kart, "border-width": 1, "border-color": kenar } },
    { selector: "node.kume", style: { "text-valign": "top", "background-opacity": 0.08, "font-size": 14 } },
    { selector: "node.biten", style: { opacity: 0.55 } },
    { selector: "node.suren", style: { "border-width": 3, "border-color": "#2f80ed" } },
    { selector: "node.soru", style: { "border-width": 3, "border-color": "#9b59b6" } },
    { selector: "node.etkilenen", style: { "border-width": 3, "border-color": "#e69500" } },
    { selector: "node.sorun", style: { "border-width": 4, "border-color": "#d9363e" } },
    { selector: "edge", style: { width: 1, "line-color": kenar, "target-arrow-color": kenar, "target-arrow-shape": "triangle", "curve-style": "bezier" } },
    { selector: "edge.ust", style: { "line-style": "dashed" } },
    { selector: ".soluk", style: { opacity: 0.12 } }
  ];
}
function grafikVurgula(cy) {
  var b = GRAF.secili && grafikBaglar(GRAF.veri, GRAF.secili);
  cy.elements().removeClass("soluk");
  if (!b || !cy.getElementById(GRAF.secili).length) return;
  var acik = {};
  [b.madde].concat(b.once, b.sonra).forEach(function (d) { acik[d.id] = true; });
  cy.nodes().not(".kume").forEach(function (n) { if (!acik[n.id()]) n.addClass("soluk"); });
  cy.edges().forEach(function (k) { if (!acik[k.source().id()] || !acik[k.target().id()]) k.addClass("soluk"); });
}
// Çizim kütüphanesi sayfada yoksa (eklenti güncellendi, pencere yeniden yüklenmedi: eski eklenti süreci cytoscape
// betiğini eklemez) dockview betiğinin yanındaki cytoscape.min.js aynı nonce ile bir kez yüklenir; bekleyenler yüklenince
// çağrılır. Dockview betiği olmayan sayfada (tarayıcı, sınama) bir şey yapılmaz. Döner: yükleme başladı / sürüyor mu.
var GRAF_YUKLE = /** @type {Array<function(): void> | null} */ (null);
function grafKutuphaneYukle(sonra) {
  if (typeof document === "undefined") return false;
  if (GRAF_YUKLE) { GRAF_YUKLE.push(sonra); return true; }
  var dock = /** @type {any} */ (document.querySelector('script[src*="dockview-core"]'));
  var src = dock && dock.getAttribute("src");
  if (!src) return false;
  GRAF_YUKLE = [sonra];
  var s = /** @type {any} */ (document.createElement("script"));
  var nonce = dock.nonce || dock.getAttribute("nonce");
  if (nonce) s.nonce = nonce;
  s.src = String(src).replace(/dockview-core\.min\.js(\?[^#]*)?/, "cytoscape.min.js");
  s.onload = function () {
    var bekleyen = GRAF_YUKLE || [];
    GRAF_YUKLE = [];
    bekleyen.forEach(function (f) { f(); });
  };
  document.head.appendChild(s);
  return true;
}
// Her yeniden çizimden sonra çağrılır; kütüphane yoksa (tarayıcıdaki Harita.html) panel metin hâlinde kalır.
function grafikUygula(v) {
  GRAF.veri = v;
  if (GRAF.cy) { GRAF.cy.destroy(); GRAF.cy = null; }
  if (GRAF.izle) { GRAF.izle.disconnect(); GRAF.izle = null; }
  var el = typeof document !== "undefined" && document.querySelector(".ekograf");
  var g = /** @type {any} */ (typeof window !== "undefined" ? window : {});
  if (!el) return;
  if (!g.cytoscape) {
    grafKutuphaneYukle(function () { if (g.cytoscape) grafikUygula(GRAF.veri); });
    return;
  }
  var ogeler = grafikOgeler(v);
  if (!ogeler.length) { el.innerHTML = '<p class="sade">Bu süzgeçte gösterilecek iş yok.</p>'; return; }
  ogeler.forEach(function (o) { if (o.position && GRAF.yer[o.data.id]) o.position = GRAF.yer[o.data.id]; });
  el.innerHTML = "";
  var ciz = function () {
    if (!el.clientWidth || !el.clientHeight) return; // gizli panel: görününce çizilir
    if (GRAF.cy) { GRAF.cy.resize(); return; }
    var cy = GRAF.cy = g.cytoscape({ container: el, elements: ogeler, layout: { name: "preset", fit: !GRAF.gorunum, padding: 20 },
      style: grafikStil(el), minZoom: 0.05, maxZoom: 3, hideEdgesOnViewport: ogeler.length > 600 });
    if (GRAF.gorunum) cy.viewport(GRAF.gorunum);
    cy.on("viewport", function () { GRAF.gorunum = { zoom: cy.zoom(), pan: { x: cy.pan().x, y: cy.pan().y } }; });
    cy.on("dragfree", "node", function () {
      cy.nodes().not(".kume").forEach(function (n) { GRAF.yer[n.id()] = { x: n.position().x, y: n.position().y }; });
    });
    cy.on("tap", function (e) {
      var madde = e.target !== cy && e.target.isNode() && e.target.data("kod");
      GRAF.secili = madde ? e.target.id() : "";
      var b = document.querySelector(".grafbilgi");
      if (b) b.innerHTML = grafikBilgi(GRAF.veri, GRAF.secili);
      grafikVurgula(cy);
    });
    grafikVurgula(cy);
  };
  if (g.ResizeObserver) { GRAF.izle = new g.ResizeObserver(ciz); GRAF.izle.observe(el); }
  ciz();
}
if (typeof document !== "undefined" && document.addEventListener) {
  document.addEventListener("change", function (e) {
    var t = /** @type {any} */ (e.target);
    if (!t || !t.classList || !(t.classList.contains("grafdurum") || t.classList.contains("grafdal"))) return;
    var d = /** @type {any} */ (document.querySelector(".grafdurum")), a = /** @type {any} */ (document.querySelector(".grafdal"));
    grafikSec(d && d.value, a && a.value);
    grafikUygula(GRAF.veri);
  });
  document.addEventListener("click", function (e) {
    var t = /** @type {Element | null} */ (e.target);
    if (t && t.closest && t.closest(".grafsigdir") && GRAF.cy) GRAF.cy.fit(undefined, 20);
  });
}

var OLAY_EN_COK = 8;
var OLAY_TURU = [["biten", "Bitti"], ["acilan", "Açıldı"], ["reddedilen", "Geri çevrildi"], ["iptal", "İptal"]];
function sonOlaylar(zaman) {
  var l = [];
  (zaman || []).forEach(function (g) {
    OLAY_TURU.forEach(function (t) {
      (g[t[0]] || []).forEach(function (m) {
        if (l.length < OLAY_EN_COK) l.push('<span class="sade">' + esc(String(g.gun).slice(8, 10) + "." + String(g.gun).slice(5, 7)) + " " + t[1] + ":</span> " + kod(m));
      });
    });
  });
  return l;
}
function genelPanel(v) {
  var p = (v || {}).pano || {}, b = p.bitis;
  if (!b) return "";
  var y = Math.max(0, Math.min(100, Math.trunc(Number(b.yuzde) || 0)));
  var biten = Number(b.biten) || 0, toplam = Number(b.toplam) || 0;
  var g = "<h4>İlerleme</h4><p>%" + y + ' <progress max="100" value="' + y + '"></progress></p>' +
    "<p>" + biten + " biten · " + Math.max(0, toplam - biten) + " bekleyen iş · " + Number((p.kisiden || {}).sayi || 0) + " soru senden cevap bekliyor</p>";
  // Aktif proje: açık proje ile sırada ya da yarım işi olan bağlı projeler
  var aktif = [esc(v.proje || "bu proje") + " %" + y].concat((v.motorlar || []).filter(function (m) {
    return m.kurulu && (m.imlec || (m.yarim || []).length);
  }).map(function (m) { return esc(m.ad) + " %" + Math.trunc(Number(m.yuzde) || 0); }));
  g += "<h4>Aktif projeler (" + aktif.length + ")</h4>" + liste(aktif);
  var acik = (v.sorunlar || {}).acik || [];
  g += "<h4>Engeller</h4><p>" + Number(b.engelli || 0) + " engelli iş · " + acik.length + " açık sorun</p>" +
    liste(acik.slice(0, 3).map(function (x) { return ac("sorun", x.id, esc(sorunBaslik(x.baslik))); }));
  var c = (p.commitlenmemis || {}).son_commit;
  g += "<h4>Son commit</h4>" + (c ? "<p><code>" + esc(c.sha) + "</code> " + esc(c.konu) +
    (tamZaman(c.zaman) ? ' <span class="sade">' + tamZaman(c.zaman) + "</span>" : "") + "</p>" : '<p class="sade">Commit yok.</p>');
  var olay = sonOlaylar(v.zaman);
  g += "<h4>Son olaylar</h4>" + (olay.length ? liste(olay) : '<p class="sade">Olay yok.</p>');
  return kutu("genelkutu", "Genel Bakış", g);
}

// Paneller (MOT-HRT-29b): her bölüm bir panel. Başlıktan basılı tutup sürüklenir (yer değişir), sağ alt köşeden
// boyutlanır, × ile gizlenir; "Paneller" menüsünden geri açılır. Varsayılan genişlik satırın yüzdesi.
// Dördüncü öğe: başlığın altındaki tek satırlık açıklama (panel ne ile ilgili).
// Birleşenler: Nerede kaldık + Sırada = "durum"; Sorunlar + Yolda çıkan hatalar = "sorunlar"; Bitiş + 7 günlük özet = "ilerleme".
// Beşinci öğe: panelin sekmesi (MOT-HRT-55).
/** @type {Array<[string, string, number, string, string]>} [kimlik, başlık, varsayılan genişlik %, açıklama, sekme] */
var PANELLER = [
  ["canli", "Canlı koşu", 100, "İki bilgisayar: koşu, ajanlar, dal, test, vekil, kuyruk ve olaylar; başlat / duraklat / devam / durdur.", "pano"],
  ["beklenen", "Senden beklenen", 30, "Cevabını ya da onayını bekleyen sorular; cevaplayınca iş sürer.", "pano"],
  ["durum", "Nerede kaldık, sırada ne var", 35, "Son biten iş, şimdi yapılan ve sıradaki beş iş.", "pano"],
  ["sorunlar", "Sorunlar ve dersler", 35, "İşi durduran açık sorunlar; altta geri çevrilen işler ve hatalardan çıkan dersler.", "pano"],
  ["yol", "Yol haritası", 70, "Bütün işler dal dal; bir işe tıklayınca ayrıntısı yandaki panelde açılır.", "pano"],
  ["ayrinti", "Ayrıntı", 30, "Yol haritasında seçilen işin açıklaması, durumu ve bağlı kararları.", "pano"],
  ["genel", "Genel Bakış", 60, "Tek bakışta: ilerleme, aktif projeler, biten ve bekleyen, engeller, son commit ve son olaylar.", "genel"],
  ["ilerleme", "İlerleme", 40, "Bitişe ne kadar kaldı, kilometre taşları ve son yedi günün biten / açılan iş sayıları.", "genel"],
  ["makineler", "Bilgisayarlar", 100, "İki bilgisayar: koşu, görev, ölçümler ve Git eşitliği; bağlantı yoksa son bilinen durum.", "genel"],
  ["gece", "Gece raporu ve limitler", 50, "Son gece koşusunun özeti ve hesapların kullanım limitleri.", "genel"],
  ["kosusonu", "Koşu sonu", 50, "Koşu bitince elde kalan: commit'lenmemiş dosyalar, yolda çıkan işler, commit / push düğmeleri.", "genel"],
  ["projeler", "Projeler", 50, "Açık proje ve bağlı projeler: ilerleme, sıradaki iş; seçip aç ya da haritasına git.", "projeler"],
  ["depolar", "Git / Ortak Depolar", 50, "Bu depo (dal, son commit, commit'lenmemiş dosyalar) ve bağlı projelerin klasörleri.", "projeler"],
  ["grafik", "Ekosistem Haritası", 100, "İşler ve bağlantıları: yakınlaştır, sürükle, süz; düğüme tıkla, bağlılar ve sorun etkisi görünsün.", "projeler"],
  ["isler", "İş Listesi", 50, "Açık işler durumuna göre: yapılan, yarım, soru bekleyen, engelli, sırada.", "isler"],
  ["toplama", "Toplama", 50, "Projede dağınık bulunan işler: her biri için öneri, onayla ya da reddet.", "isler"],
  ["kararlar", "Kararlar", 50, "Sorulara verilen cevaplar; her biri bir karar notu olarak saklanır.", "isler"],
  ["bilgi", "Bilgi ve Kararlar", 50, "Verilen kararlar ve hatalardan çıkan dersler; tıklayınca not açılır.", "isler"],
  ["araclar", "Skills / MCP / Hooks", 50, "Kurulu skill, ajan, eklenti, MCP sunucusu ve kancalar.", "araclar"],
  ["modeller", "Modeller", 50, "İşlerin hangi model ve efor kademesiyle yürüdüğü, ucuzdan pahalıya.", "araclar"],
  ["ayarlar", "Ayarlar", 100, "Bu projede geçerli kurallar; salt okunur.", "araclar"]];

// Sekmeler (MOT-HRT-55): en çok bakılan ve birlikte kullanılan paneller Pano'da; ötekiler konusuna göre ayrı
// sekmede, her biri tam boy okunur. Panel yoksa sekme de görünmez (Komutlar her zaman var).
/** @type {Array<[string, string, string]>} [kimlik, başlık, açıklama] */
var SEKMELER = [
  ["pano", "Pano", "Canlı koşu, senden beklenen, sıradaki iş, sorunlar ve yol haritası"],
  ["genel", "Genel bakış", "İlerleme, iki bilgisayar, gece raporu ve koşu sonu"],
  ["projeler", "Projeler", "Bağlı projeler, Git depoları ve ekosistem haritası"],
  ["isler", "İşler ve kararlar", "İş listesi, toplama, kararlar ve dersler"],
  ["araclar", "Araçlar", "Skill, MCP, kanca, model ve ayarlar"],
  ["komutlar", "Komutlar", "Komutlar ve adım adım tarifler"]];

// Panel kayıt defteri (EKO-CKR-4b): panel tablosunun tek kaynağı; her kayıt şema `panel.v1`.
/**
 * @returns {Array<{sema: string, kimlik: string, baslik: string, genislik: number, aciklama: string, sekme: string}>} panel kayıtları
 */
function panelKayit() {
  return PANELLER.map(function (x) {
    return { sema: "panel.v1", kimlik: x[0], baslik: x[1], genislik: x[2], aciklama: x[3] || "", sekme: x[4] || "pano" };
  });
}

/**
 * @param {string} id panel kimliği
 * @returns {object|null} panelin kaydı, yoksa null
 */
function panelBul(id) {
  return panelKayit().filter(function (r) { return r.kimlik === id; })[0] || null;
}

// Veri sözleşmesi (EKO-CKR-4d): kokpitin beklediği `yh eko veri --json` şema sürümü; motordaki `EKO_SEMA` / `eko.sema.BICIM` ile aynı.
var EKO_SEMA_BEKLENEN = 1;

/**
 * Veri ucunun şema sürümünü kokpitin beklediğiyle karşılaştırır; fark varsa görünür uyarı üretir.
 * @param {any} veri `yh eko veri --json` çıktısı
 * @returns {string} uyarı HTML'i; sürüm uyuyorsa boş
 */
function ekoSemaUyari(veri) {
  var s = veri && typeof veri === "object" ? veri.sema : undefined;
  if (s === EKO_SEMA_BEKLENEN) return "";
  var ne = s === undefined || s === null ? "veri sürümü yok" : "veri sürümü " + s + ", kokpit " + EKO_SEMA_BEKLENEN + " bekliyor";
  return '<p class="bayat sema-uyari" role="alert">⚠ Ekosistem verisi bu kokpitle uyuşmuyor (' + esc(String(ne)) +
    "). Kokpiti ve motoru aynı sürüme getir; görünenler eksik ya da yanlış olabilir.</p>";
}

/**
 * @param {string} id panel kimliği
 * @returns {string} panelin sekmesi
 */
function panelSekme(id) {
  var s = "pano";
  PANELLER.forEach(function (x) { if (x[0] === id) s = x[4] || "pano"; });
  return s;
}

function panelAciklama(id) {
  var a = "";
  PANELLER.forEach(function (x) { if (x[0] === id) a = x[3] || ""; });
  return a;
}
var PANEL_ARA = 12; // panel arası boşluk (px); CSS .pano gap (12px) ile aynı olmalı, yoksa dolu satır taşar

// Yüzde genişlik boşluk payıyla: bir satırdaki yüzdeler toplamı 100 ise satır tam dolar.
/**
 * @param {number | string} p satır yüzdesi
 * @returns {string} CSS calc() genişliği
 */
function panelGenislik(p) { var y = Number(p) || 100; return "calc(" + y + "% - " + PANEL_ARA + "px + " + (PANEL_ARA * y / 100).toFixed(2) + "px)"; }

function panelYap(id, html) {
  var gen = 100;
  PANELLER.forEach(function (x) { if (x[0] === id) gen = x[2]; });
  // Pano dışındaki sekmede panel tam boy okunur: "Detaylar →" (Pano'daki Ayrıntı'ya yazar) gerekmez
  if (panelSekme(id) !== "pano") html = html.replace('<button type="button" class="detaylar">Detaylar →</button>', "");
  return html.replace(/^<section class="kutu([^"]*)"/, '<section class="kutu panel p-' + id + '$1" data-panel="' + id + '" style="width:' + panelGenislik(gen) + '"')
    .replace(/<h3>/, '<h3 class="ph" draggable="true" title="Basılı tut, sürükle: yerini değiştir">')
    .replace(/<\/h3>/, '<button type="button" class="pgizle" data-panel="' + id + '" title="Paneli gizle" aria-label="Paneli gizle">×</button></h3>' +
      (panelAciklama(id) ? '<p class="paciklama">' + esc(panelAciklama(id)) + "</p>" : ""));
}

function panelMenuHtml() {
  return '<span class="panelsec"><button type="button" class="panelmenu-ac" aria-haspopup="true" title="Panelleri göster / gizle">Paneller</button>' +
    '<div class="panelmenu" hidden>' + SEKMELER.map(function (s) {
      var l = PANELLER.filter(function (x) { return (x[4] || "pano") === s[0]; });
      return l.length ? '<div class="pm-grup">' + esc(s[1]) + "</div>" + l.map(function (x) {
        return '<label><input type="checkbox" class="panelgoster" data-panel="' + x[0] + '" checked> ' + esc(x[1]) + "</label>";
      }).join("") : "";
    }).join("") + '<button type="button" class="duzen-sifirla">Düzeni sıfırla</button></div></span>';
}

// Komutlar sekmesi (MOT-HRT-27a): komut, ne yapar, ne zaman; tarifler adım adım, sıradaki adım vurgulu, kopyala düğmesi.
// Seçili sekme (MOT-HRT-55): bilinmeyen ad Pano'ya düşer.
var SEKME = "pano";
/**
 * @param {string} ad sekme kimliği (SEKMELER)
 * @returns {string} geçerli sekme
 */
function sekmeYap(ad) {
  SEKME = SEKMELER.some(function (s) { return s[0] === ad; }) ? ad : "pano";
  return SEKME;
}
function kopyaDugme(metin) {
  return '<button type="button" class="kopyala" data-metin="' + esc(metin) + '" title="Komutu panoya kopyala">Kopyala</button>';
}
function komutlarHtml(veri) {
  var k = (veri && veri.komutlar) || {}, liste = k.liste || [], tarifler = k.tarifler || [];
  var tablo = '<table class="komutlar"><thead><tr><th>Komut</th><th>Ne yapar</th><th>Ne zaman</th><th></th></tr></thead><tbody>' +
    liste.map(function (c) {
      return "<tr><td><code>" + esc(c.ad) + "</code>" + (c.arguman ? ' <span class="sade">' + esc(c.arguman) + "</span>" : "") + "</td><td>" +
        esc(c.ne) + "</td><td>" + esc(c.zaman) + "</td><td>" + kopyaDugme(c.ad) + "</td></tr>";
    }).join("") + "</tbody></table>";
  var tarif = tarifler.map(function (t) {
    return '<section class="kutu tarif"><h3>' + esc(t.ad) + "</h3><ol>" + (t.adimlar || []).map(function (a, i) {
      var sira = i === t.siradaki;
      return '<li class="adim' + (sira ? " siradaki" : "") + '"' + (sira ? ' aria-current="step"' : "") + "><code>" + esc(a.komut) + "</code> " +
        esc(a.ne) + (sira ? ' <span class="burada">sıradaki</span>' : "") + " " + kopyaDugme(a.komut) + "</li>";
    }).join("") + "</ol></section>";
  }).join("");
  return '<div class="komutsekme"><section class="kutu"><h3>Komutlar</h3>' + tablo + "</section><h3>Tarifler</h3>" + tarif + "</div>";
}

/**
 * Panolu yerleşim HTML'i (sekme, paneller, canlı bant).
 * @param {Veri} veri
 * @param {any} [z] yerleşim durumu (sayfadan)
 * @param {any} [canli] kos_canli.json içeriği
 * @returns {string}
 */
function yerlesimHtml(veri, z, canli) {
  var v = veri || {}, p = v.pano || {};
  var simdi = Date.now() / 1000;
  var genel = genelPanel(v);
  var grafik = grafikPanel(v);
  var paneller = [
    ["canli", '<section class="kutu"><h3>Canlı koşu</h3><div id="canlibant">' + operasyonHtml(OP_MODEL, canli, simdi, v, OP_HATA) + "</div></section>"],
  ].concat([
    ["beklenen", kartSar(beklenen(p, v))], ["durum", kartSar(durumPanel(p, v))],
    ["sorunlar", kartSar(sorunPanel(v))],
    // K-0247: yol + ayrıntı ilk kart satırının hemen altında; yoksa ilk ekrana sığmaz
    ["yol", '<section class="kutu"><h3>Yol haritası</h3><div class="kgovde metro-kolon" id="yol"></div></section>'],
    ["ayrinti", '<section class="kutu"><h3>Ayrıntı</h3><div class="kgovde ayrinti" id="ayrinti"><p class="sade">Bir maddeye tıkla: ayrıntısı burada açılır.</p></div></section>']
  ]).concat(genel ? [["genel", genel]] : [])
    // EKO-KPT-12: tam genişlik paneller yol haritasının altında; üstte olursa harita ilk ekrandan düşer
    .concat((v.serit || {}).ekip ? [["makineler", makinelerPanel(v, canli)]] : []).concat((v.motorlar || []).length ? [["projeler", projelerPanel(v)]] : []).concat(grafik ? [["grafik", grafik]] : [])
    .concat(YENI_SEKMELER.map(function (x) { return [x[0], x[1](v)]; }).filter(function (x) { return x[1]; })).concat(v.toplama ? [["toplama", kartSar(toplamaPanel(v))]] : []).concat([
    ["kosusonu", kartSar(kosuSonu(p))], ["ilerleme", kartSar(ilerlemePanel(p, v))]
  ]).concat(altSerit(v).slice(1)); // altSerit[0] = 7 günlük özet, İlerleme panelinde
  // MOT-HRT-55: paneller sekmelerine dağılır; paneli olmayan sekme görünmez, seçili sekme yoksa Pano açılır
  var grup = {};
  paneller.forEach(function (x) { var s = panelSekme(x[0]); (grup[s] = grup[s] || []).push(x); });
  var gorunen = SEKMELER.filter(function (s) { return s[0] === "pano" || s[0] === "komutlar" || (grup[s[0]] || []).length; });
  var secili = gorunen.some(function (s) { return s[0] === SEKME; }) ? SEKME : "pano";
  var sekmeler = '<nav class="sekmeler" role="tablist" aria-label="Harita sekmeleri">' + gorunen.map(function (x) {
    var on = secili === x[0];
    return '<button type="button" role="tab" class="sekme" id="sekme-' + x[0] + '" data-sekme="' + x[0] + '" aria-selected="' + on +
      '" tabindex="' + (on ? "0" : "-1") + '" title="' + esc(x[2]) + '">' + esc(x[1]) + "</button>";
  }).join("") + "</nav>";
  function govde(id) { return (grup[id] || []).map(function (x) { return panelYap(x[0], x[1]); }).join(""); }
  var oteki = gorunen.filter(function (s) { return s[0] !== "pano" && s[0] !== "komutlar"; }).map(function (s) {
    return '<div role="tabpanel" aria-labelledby="sekme-' + s[0] + '" id="sekme-govde-' + s[0] + '" class="sekmegovde" data-sekme-govde="' + s[0] + '"' +
      (secili === s[0] ? "" : " hidden") + '><div class="pano" id="pano-' + s[0] + '">' + govde(s[0]) + "</div></div>";
  }).join("");
  return ustSerit(v, z) + sekmeler + '<div role="tabpanel" data-sekme-govde="komutlar" id="komutlar" class="sekmegovde"' + (secili === "komutlar" ? "" : " hidden") + ">" + komutlarHtml(v) + "</div>" +
    '<div role="tabpanel" aria-labelledby="sekme-pano" data-sekme-govde="pano" id="panoSekme"' + (secili === "pano" ? "" : " hidden") + '><div id="sonbak"></div>' + basla(v) +
    '<div class="pano" id="pano">' + govde("pano") + "</div></div>" + oteki;
}

// Yol (MOT-HRT-2b): alan başına bir dal şeridi; ilerleme, Buradasın, biten dallar katlı.
var DURUM = { "x": "☑", " ": "☐", "/": "◐", "y": "◑", "?": "?", "!": "!", "-": "–" };
// Tek durum adı tablosu (MOT-HRT-12): süzgeç, renk anahtarı, çekmeceler ve metro aynı adı yazar.
// "y" gerçek durum değil: `[/]` madde ve yarim: true (kos ya da açık oturum üzerinde değil).
var DURUMAD = { "x": "Tamamlanan", "/": "Devam eden", "y": "Yarım kalan", " ": "Sırada", "?": "Soru bekleyen", "!": "Engelli", "-": "İptal edilen" };

// Maddenin gösterim anahtarı: yarım kalan `/` maddesi "y" olur.
function durumAnahtar(m) { return m && m.durum === "/" && m.yarim ? "y" : (m && m.durum) || " "; }
function durumAdi(m) { return DURUMAD[durumAnahtar(m)] || DURUMAD[" "]; }
var BITTI = "x-";

function maddeHtml(m, cocuk, burada) {
  var kendi = '<button type="button" class="mad" data-kod="' + esc(m.kod) + '" title="' + esc(durumAdi(m)) + '">' +
    (DURUM[durumAnahtar(m)] || "☐") + " " + kodDuz(m) + "</button> " + ac("madde", m.kod, "↗").replace('class="ac"', 'class="ac vsac"') +
    (m.kod === burada ? ' <span class="burada">◀ Buradasın</span>' : "");
  return "<li>" + kendi + (cocuk ? "<ul>" + cocuk + "</ul>" : "") + "</li>";
}

function suzgecVar(z) { return !!(z && (z.q || z.durum || z.dal)); }

function eslesir(m, z) {
  var q = String(z.q || "").trim().toLowerCase();
  if (q && (m.kod + " " + m.baslik).toLowerCase().indexOf(q) < 0) return false;
  if (z.durum && durumAnahtar(m) !== z.durum) return false;
  if (z.dal && m.alan !== z.dal) return false;
  return true;
}

// Arama kutusu, durum ve dal seçicisi, renk anahtarı, tema düğmesi.
function suzgecHtml(veri, z) {
  var v = veri || {}, y = v.yol || [], s = z || {}, alanlar = [];
  y.forEach(function (m) { if (alanlar.indexOf(m.alan) < 0) alanlar.push(m.alan); });
  function sec(ad, deger, secenekler) {
    return '<select class="' + ad + '"><option value="">' + (ad === "f-durum" ? "Tüm durumlar" : "Tüm dallar") + "</option>" +
      secenekler.map(function (o) {
        return '<option value="' + esc(o[0]) + '"' + (o[0] === deger ? " selected" : "") + ">" + esc(o[1]) + "</option>";
      }).join("") + "</select>";
  }
  var durumlar = Object.keys(DURUMAD).map(function (k) { return [k, DURUMAD[k]]; });
  var anahtar = Object.keys(DURUMAD).map(function (k) {
    return '<span class="d-' + (k === " " ? "bos" : esc(k)) + '">' + DURUM[k] + " " + esc(DURUMAD[k]) + "</span>";
  }).join(" ");
  return '<div class="suzgec"><input type="search" class="f-q" placeholder="Ara: kimlik, başlık ya da not" value="' + esc(s.q || "") + '">' +
    sec("f-durum", s.durum, durumlar) + sec("f-dal", s.dal, alanlar.map(function (a) { return [a, a]; })) +
    '<button type="button" class="tema">Tema</button><span class="anahtar sade">Renk anahtarı: ' + anahtar +
    ' <span class="burada">Buradasın</span></span></div>';
}

// Buradasın kodu tek kaynaktan (MOT-HRT-30a): koşu canlıysa canlı madde, değilse panodaki şimdi. canliD: eklentinin canliDurum'u.
function buradaKod(v, canliD) {
  if (canliD && canliD.canli && canliD.kod && !canliD.kapandi) return canliD.kod;
  return (((v || {}).pano || {}).simdi || {}).kod;
}

function yolHtml(veri, suz, canliD) {
  var v = veri || {}, liste = v.yol || [], burada = buradaKod(v, canliD);
  if (!liste.length) return '<div class="yol"><p>Yol verisi yok.</p></div>';
  var suzuk = suzgecVar(suz), goster = {};
  if (suzuk) {
    var bykod = {};
    liste.forEach(function (m) { bykod[m.kod] = m; });
    liste.forEach(function (m) {
      if (!eslesir(m, suz)) return;
      for (var x = m, n = 0; x && n < 50; x = bykod[x.ust], n++) goster[x.kod] = true;
    });
    if (!Object.keys(goster).length) return '<div class="yol"><p>Eşleşen madde yok.</p></div>';
    liste = liste.filter(function (m) { return goster[m.kod]; });
  }
  var cocuklar = {}, seritler = [], kokler = {}, ustlu = {};
  liste.forEach(function (m) {
    if (m.ust) { (cocuklar[m.ust] = cocuklar[m.ust] || []).push(m); ustlu[m.ust] = true; }
    else {
      if (!kokler[m.alan]) { kokler[m.alan] = []; seritler.push(m.alan); }
      kokler[m.alan].push(m);
    }
  });
  function dal(m) { return maddeHtml(m, (cocuklar[m.kod] || []).map(dal).join(""), burada); }
  var html = seritler.map(function (alan) {
    var tum = liste.filter(function (m) { return m.alan === alan; });
    var yaprak = tum.filter(function (m) { return !ustlu[m.kod]; });
    var biten = yaprak.filter(function (m) { return BITTI.indexOf(m.durum) >= 0; }).length;
    var yuzde = yaprak.length ? Math.round(100 * biten / yaprak.length) : 0;
    var bitti = yaprak.length > 0 && biten === yaprak.length;
    var icinde = tum.some(function (m) { return m.kod === burada; });
    return '<details class="serit' + (bitti ? " biten" : "") + '"' + (bitti && !icinde && !suzuk ? "" : " open") + "><summary>" +
      esc(alan) + ' <span class="sade">' + biten + "/" + yaprak.length + " · %" + yuzde + "</span>" +
      '<span class="cubuk" role="progressbar" aria-valuenow="' + yuzde + '"><i style="width:' + yuzde + '%"></i></span></summary>' +
      "<ul>" + kokler[alan].map(dal).join("") + "</ul></details>";
  }).join("");
  return '<div class="yol">' + html + "</div>";
}

// Metro (MOT-HRT-6): ana dal başlık, yan dal = hat ("N. parça" birleşik), üst madde = istasyon. Kod varsayılan gizli (.k).
var MIKON = { "x": ["x", "✓", DURUMAD["x"]], "/": ["s", "◐", DURUMAD["/"]], "y": ["y", "◑", DURUMAD["y"]], "?": ["q", "?", DURUMAD["?"]],
  "!": ["u", "!", DURUMAD["!"]], " ": ["b", "○", DURUMAD[" "]], "-": ["i", "–", DURUMAD["-"]] };
var MRENK = ["#2bd576", "#3fa9ff", "#ffb020", "#c86bff", "#ff5d73", "#2ee6d6", "#ff8a3d", "#9ccc65", "#7c8cff", "#f06292", "#4dd0e1", "#ffca28"];

function mdur(m) { return MIKON[durumAnahtar(m)] || MIKON[" "]; }

// Hat adı: "Harita (3. parça)" -> "Harita".
function hatAdi(alan) { return String(alan || "").replace(/\s*\(\d+\.\s*parça\)\s*$/, ""); }

// Sade etiket yoksa başlık temizlenir: baştaki kod ("MOT3a "), "(F-0012 ...)" / "(K-0003)" ve sondaki "(test ...)" atılır.
function temizBaslik(b) {
  return String(b == null ? "" : b).replace(/^[A-Z]{1,3}\d+[a-z]?\s+/, "").replace(/\s*\((?:F|K)-\d{4}[^)]*\)/g, "")
    .replace(/\s*\(test[^)]*\)\s*$/, "").trim();
}

function etiket(m) {
  var s = String(m.sade || "").trim();
  return s ? { ad: s, sade: true } : { ad: temizBaslik(m.baslik), sade: false };
}

function metroHtml(veri, suz, canliD) {
  var v = veri || {}, liste = v.yol || [], burada = buradaKod(v, canliD);
  if (!liste.length) return '<div class="metro"><p>Yol verisi yok.</p></div>';
  var suzuk = suzgecVar(suz);
  if (suzuk) {
    var bykod = {}, goster = {};
    liste.forEach(function (m) { bykod[m.kod] = m; });
    liste.forEach(function (m) {
      if (!eslesir(m, suz)) return;
      for (var x = m, n = 0; x && n < 50; x = bykod[x.ust], n++) goster[x.kod] = true;
    });
    if (!Object.keys(goster).length) return '<div class="metro"><p>Eşleşen madde yok.</p></div>';
    liste = liste.filter(function (m) { return goster[m.kod]; });
  }
  var analar = [], hatlar = {}, hatSira = {};
  liste.forEach(function (m) {
    var ana = m.ana || "Genel", yan = hatAdi(m.alan), a = hatlar[ana];
    if (!a) { a = hatlar[ana] = []; analar.push(ana); hatSira[ana] = {}; }
    var h = hatSira[ana][yan];
    if (!h) { h = hatSira[ana][yan] = { ad: yan, maddeler: [] }; a.push(h); }
    h.maddeler.push(m);
  });
  var ri = 0, html = "";
  analar.forEach(function (ana) {
    html += "<h2>" + esc(ana) + "</h2>";
    hatlar[ana].forEach(function (h) {
      var renk = MRENK[ri++ % MRENK.length], kodlar = {}, ustler = {};
      h.maddeler.forEach(function (m) { kodlar[m.kod] = true; });
      h.maddeler.forEach(function (m) { if (m.ust && kodlar[m.ust]) ustler[m.ust] = true; });
      var yaprak = h.maddeler.filter(function (m) { return !ustler[m.kod] && m.durum !== "-"; });
      var biten = yaprak.filter(function (m) { return m.durum === "x"; }).length;
      var yuzde = yaprak.length ? Math.round(100 * biten / yaprak.length) : 0;
      var ist = h.maddeler.filter(function (m) { return !m.ust || !kodlar[m.ust]; });
      var icinde = h.maddeler.some(function (m) { return m.kod === burada; });
      var tam = yaprak.length > 0 && biten === yaprak.length;
      html += '<details class="hat' + (tam ? " biten" : "") + '" data-hat="' + esc(h.ad) + '" style="--renk:' + renk + '"' + (tam && !icinde && !suzuk ? "" : " open") + ">" +
        '<summary><span class="ad" style="background:' + renk + '">' + esc(h.ad) + '</span><span class="ilerleme"><i style="width:' + yuzde +
        "%;background:" + renk + '"></i></span><span class="sayi">' + biten + " / " + yaprak.length + " iş · %" + yuzde + (tam ? " · tamamlandı" : "") +
        '</span></summary><div class="ray">' + ist.map(function (m) {
          var d = mdur(m), e = etiket(m), alt = h.maddeler.filter(function (c) { return c.ust === m.kod; });
          var bit = alt.filter(function (c) { return c.durum === "x"; }).length;
          var bur = h.maddeler.some(function (c) { return c.kod === burada && (c.kod === m.kod || c.ust === m.kod); });
          return '<div class="ist" data-kod="' + esc(m.kod) + '">' + (bur ? '<span class="burada">Buradasın</span>' : "") +
            '<span class="dur ' + d[0] + '">' + d[1] + '</span><span class="etiket' + (e.sade ? "" : " tureme") + '" title="' + esc(m.baslik) + '">' +
            esc(e.ad) + '</span><span class="alt">' + (alt.length ? bit + " / " + alt.length + " adım" : d[2]) +
            ' <span class="k">' + esc(m.kod) + "</span></span></div>";
        }).join("") + "</div></details>";
    });
  });
  return '<div class="metro">' + html + '<p class="not">İtalik yazılar: düz Türkçe açıklama yok, teknik başlık temizlenerek gösterildi.</p></div>';
}

// Hat görünümü (MOT-HRT-16b): alanlar soldan sağa tek hatta istasyon (ad + %), renk alanın durumundan, Buradasın rozeti; tıklayınca alan maddeleri sağ panelde.
function alanlar(liste) {
  var sira = [], tab = {};
  liste.forEach(function (m) {
    var ad = hatAdi(m.alan), a = (m.ana || "Genel") + "|" + ad;
    if (!tab[a]) { tab[a] = { ad: ad, ana: m.ana || "Genel", maddeler: [] }; sira.push(tab[a]); }
    tab[a].maddeler.push(m);
  });
  sira.forEach(function (h) {
    var kodlar = {}, ustler = {};
    h.maddeler.forEach(function (m) { kodlar[m.kod] = true; });
    h.maddeler.forEach(function (m) { if (m.ust && kodlar[m.ust]) ustler[m.ust] = true; });
    var yaprak = h.maddeler.filter(function (m) { return !ustler[m.kod] && m.durum !== "-"; });
    var say = function (d) { return yaprak.filter(function (m) { return m.durum === d; }).length; };
    h.biten = say("x"); h.toplam = yaprak.length;
    h.yuzde = h.toplam ? Math.round(100 * h.biten / h.toplam) : 0;
    h.tam = h.toplam > 0 && h.biten === h.toplam;
    // Durum önceliği: engel > soru > bitti > devam > yapılacak
    h.durum = say("!") ? "u" : say("?") ? "q" : h.tam ? "x" : (say("/") || h.biten) ? "s" : "b";
  });
  return sira;
}
var HATRENK = { x: "#2bd576", s: "#ffb020", q: "#3fa9ff", u: "#ff5d73", b: "#8a94a8" };
var HATAD = { x: "Bitti", s: "Devam ediyor", q: "Soru bekliyor", u: "Engelli", b: "Yapılacak" };

function metroHatHtml(veri, suz, canliD) {
  var v = veri || {}, liste = v.yol || [], burada = buradaKod(v, canliD);
  if (!liste.length) return '<div class="mhat"><p>Yol verisi yok.</p></div>';
  if (suzgecVar(suz)) liste = liste.filter(function (m) { return eslesir(m, suz); });
  if (!liste.length) return '<div class="mhat"><p>Eşleşen madde yok.</p></div>';
  var hl = alanlar(liste), bi = -1;
  hl.forEach(function (h, i) { if (bi < 0 && h.maddeler.some(function (m) { return m.kod === burada; })) bi = i; });
  if (bi < 0) hl.forEach(function (h, i) { if (bi < 0 && !h.tam) bi = i; });
  var W = 150, X0 = 75, Y = 60, gen = X0 * 2 + (hl.length - 1) * W, g = "";
  hl.forEach(function (h, i) {
    if (!i) return;
    var x = X0 + i * W;
    g += '<line class="hat-kol" x1="' + (x - W) + '" y1="' + Y + '" x2="' + x + '" y2="' + Y + '" stroke="' + (hl[i - 1].tam ? HATRENK.x : HATRENK.b) + '" stroke-width="8"/>';
  });
  hl.forEach(function (h, i) {
    var x = X0 + i * W, r = HATRENK[h.durum], ad = h.ad.length > 18 ? h.ad.slice(0, 17) + "…" : h.ad;
    var isaret = h.durum === "x" ? "✓" : h.durum === "q" ? "?" : h.durum === "u" ? "!" : "";
    g += '<g class="hist durum-' + h.durum + '" data-ana="' + esc(h.ana) + '" data-hat="' + esc(h.ad) + '" tabindex="0" role="button">' +
      "<title>" + esc(h.ad) + " · " + HATAD[h.durum] + " · %" + h.yuzde + "</title>" +
      (i === bi ? '<g class="burada-rozet"><rect x="' + (x - 40) + '" y="0" width="80" height="22" rx="11" fill="#ffb020"/><text x="' + x + '" y="16" text-anchor="middle" font-size="12" font-weight="700" fill="#1a1200">Buradasın</text><path d="M' + (x - 6) + " 22 L" + (x + 6) + " 22 L" + x + ' 30 Z" fill="#ffb020"/></g>' : "") +
      '<circle cx="' + x + '" cy="' + Y + '" r="17" fill="' + r + '" stroke="#0b0f16" stroke-width="4"/>' +
      '<text x="' + x + '" y="' + (Y + 5) + '" text-anchor="middle" font-size="14" font-weight="800" fill="#0b0f16">' + isaret + "</text>" +
      '<text class="hat-ad" x="' + x + '" y="' + (Y + 40) + '" text-anchor="middle" font-size="13" font-weight="650" fill="currentColor">' + esc(ad) + "</text>" +
      '<text class="hat-yuzde" x="' + x + '" y="' + (Y + 57) + '" text-anchor="middle" font-size="12" fill="' + r + '">%' + h.yuzde + "</text></g>";
  });
  var yuk = Y + 70;
  return '<div class="mhat"><svg class="hat-svg" width="' + gen + '" height="' + yuk + '" viewBox="0 0 ' + gen + " " + yuk + '" role="img" aria-label="Yol hattı">' + g + "</svg></div>";
}

// Metro ağacı (MOT-HRT-29a): ana dallar tek hatta; ana dala tıklayınca altında o dalın alt dalları, alt dala tıklayınca
// maddeleri açılır. Her satır yatay kayar. Maddeye tıklayınca açıklaması altta açılır. sec = {ana, alan, madde}:
// undefined = varsayılan (Buradasın'ın dalı), "" = kapalı. Seçili istasyon vurgulu; aynısına yeniden tıklamak kapatır.
var DURRENK = { x: HATRENK.x, s: HATRENK.s, y: HATRENK.s, q: HATRENK.q, u: HATRENK.u, b: HATRENK.b, i: HATRENK.b };
var DURISARET = { x: "✓", q: "?", u: "!", s: "", b: "" };

function anaDallar(liste) {
  var sira = [], tab = {};
  alanlar(liste).forEach(function (h) {
    var a = tab[h.ana];
    if (!a) { a = tab[h.ana] = { ad: h.ana, alanlar: [], biten: 0, toplam: 0 }; sira.push(a); }
    a.alanlar.push(h); a.biten += h.biten; a.toplam += h.toplam;
  });
  sira.forEach(function (a) {
    var d = a.alanlar.map(function (h) { return h.durum; });
    a.yuzde = a.toplam ? Math.round(100 * a.biten / a.toplam) : 0;
    a.tam = a.toplam > 0 && a.biten === a.toplam;
    a.durum = d.indexOf("u") >= 0 ? "u" : d.indexOf("q") >= 0 ? "q" : a.tam ? "x" : (d.indexOf("s") >= 0 || a.biten) ? "s" : "b";
  });
  return sira;
}

function mIstasyon(sinif, veri, renk, isaret, ad, alt, secili, burada, baslik) {
  return '<button type="button" class="mist ' + sinif + (secili ? " secili" : "") + '" ' + veri + ' style="--renk:' + renk + '"' +
    (baslik ? ' title="' + esc(baslik) + '"' : "") + ">" + (burada ? '<span class="burada">Buradasın</span>' : "") +
    '<span class="mnok">' + isaret + '</span><span class="mist-ad">' + esc(ad) + '</span><span class="malt">' + alt + "</span></button>";
}

function mSatir(baslik, renk, ic) {
  return '<div class="msatir"><div class="msatir-bas sade">' + baslik + '</div><div class="mray"><div class="mray-ic" style="--renk:' + renk + '">' + ic + "</div></div></div>";
}

function metroAgacHtml(veri, suz, sec, se, canliD) {
  var v = veri || {}, liste = v.yol || [], burada = buradaKod(v, canliD);
  if (!liste.length) return '<div class="magac"><p>Yol verisi yok.</p></div>';
  if (suzgecVar(suz)) liste = liste.filter(function (m) { return eslesir(m, suz); });
  if (!liste.length) return '<div class="magac"><p>Eşleşen madde yok.</p></div>';
  sec = sec || {};
  var anas = anaDallar(liste), bm = liste.filter(function (m) { return m.kod === burada; })[0];
  var bAna = bm ? bm.ana || "Genel" : "", bAlan = bm ? hatAdi(bm.alan) : "";
  var ana = sec.ana !== undefined ? sec.ana : bAna;
  var A = anas.filter(function (a) { return a.ad === ana; })[0];
  var alan = A ? (sec.alan !== undefined ? sec.alan : (ana === bAna ? bAlan : "")) : "";
  var H = A ? A.alanlar.filter(function (h) { return h.ad === alan; })[0] : null;
  var g = mSatir("Ana dallar", HATRENK.b, anas.map(function (a) {
    return mIstasyon("m-ana", 'data-ana="' + esc(a.ad) + '"', HATRENK[a.durum], DURISARET[a.durum], a.ad,
      "%" + a.yuzde + " · " + a.biten + "/" + a.toplam, a.ad === ana, a.ad === bAna, a.ad + " · " + HATAD[a.durum] + " · tıkla: alt dallar");
  }).join(""));
  if (A) g += mSatir(esc(A.ad) + " › alt dallar (" + A.alanlar.length + ")", HATRENK[A.durum], A.alanlar.map(function (h) {
    return mIstasyon("m-alan", 'data-alan="' + esc(h.ad) + '"', HATRENK[h.durum], DURISARET[h.durum], h.ad,
      "%" + h.yuzde + " · " + h.biten + "/" + h.toplam, h.ad === alan, A.ad === bAna && h.ad === bAlan, h.ad + " · " + HATAD[h.durum] + " · tıkla: maddeler");
  }).join(""));
  if (H) {
    var kodlar = {};
    H.maddeler.forEach(function (m) { kodlar[m.kod] = true; });
    var ust = H.maddeler.filter(function (m) { return !m.ust || !kodlar[m.ust]; });
    g += mSatir(esc(A.ad) + " › " + esc(H.ad) + " › maddeler (" + ust.length + ")", HATRENK[H.durum], ust.map(function (m) {
      var d = mdur(m), e = etiket(m), alt = H.maddeler.filter(function (c) { return c.ust === m.kod; });
      var bit = alt.filter(function (c) { return c.durum === "x"; }).length;
      var bur = m.kod === burada || alt.some(function (c) { return c.kod === burada; });
      return mIstasyon("m-mad" + (e.sade ? "" : " tureme"), 'data-kod="' + esc(m.kod) + '"', DURRENK[d[0]] || HATRENK.b, d[1], e.ad,
        esc(alt.length ? bit + "/" + alt.length + " adım" : d[2]) + ' <span class="k">' + esc(m.kod) + "</span>", m.kod === sec.madde, bur, m.baslik);
    }).join(""));
  }
  if (sec.madde && !(se && se.disari)) g += maddeAciklamaHtml(v, sec.madde); // disari: açıklama Ayrıntı panelinde
  return '<div class="magac">' + g + "</div>";
}

// VS Code'da aç: maddenin plan notu (planlar/KOD-….md; yoksa `yh plan` açar). Yanında alan notundaki satır.
function planDugme(kod) {
  return '<button type="button" class="planac vsac" data-kod="' + esc(kod) + '" title="Maddenin plan dosyasını (planlar/' + esc(kod) + "-….md) VS Code'da açar; yoksa oluşturur\">VS Code'da aç</button> " +
    ac("madde", kod, "alan notundaki satır").replace('class="ac"', 'class="ac vsac notsatir sade"');
}

// Madde açıklaması (metro ağacının altında): ne olduğu, ne beklendiği, kanıt, alt adımlar (tıklanır), bağlı kayıtlar.
function maddeAciklamaHtml(v, kodu) {
  var liste = v.yol || [], m = liste.filter(function (x) { return x.kod === kodu; })[0];
  if (!m) return "";
  var d = mdur(m), e = etiket(m), a = (v.ayrinti || {})[kodu] || {};
  var g = '<div class="maciklama" data-kod="' + esc(kodu) + '"><button type="button" class="m-kapat" title="Kapat" aria-label="Açıklamayı kapat">×</button>' +
    '<div class="sade">' + esc(m.ana || "") + " › " + esc(hatAdi(m.alan)) + (m.ust ? " › " + esc(m.ust) : "") + "</div>" +
    '<h4><span class="kodrozet" title="Madde kodu">' + esc(m.kod) + "</span> " + esc(e.ad) + "</h4>" + '<div><i class="ik ' + d[0] + '">' + d[1] + "</i> " + esc(d[2]) + "</div>";
  if (e.sade && m.baslik && m.baslik !== e.ad) g += '<p class="sade">Teknik başlık: ' + esc(m.baslik) + "</p>";
  if (a.kabul) {
    var bitti = m.durum === "x";
    g += '<div class="kabul"><b>Ne bekleniyor:</b><ul class="tikli">' + String(a.kabul).split(/\s*;\s*/).filter(Boolean).map(function (o) {
      return '<li><input type="checkbox" disabled' + (bitti ? " checked" : "") + "> " + esc(o) + "</li>";
    }).join("") + "</ul></div>";
  }
  if (a.kanit) g += "<p><b>Kanıt:</b> " + dosyaBagla(esc(a.kanit)) + "</p>";
  if (a.onay) g += "<p><b>Onay:</b> " + esc(a.onay) + "</p>";
  var alt = liste.filter(function (c) { return c.ust === kodu; });
  if (alt.length) g += "<div><b>Alt adımlar (" + alt.filter(function (c) { return c.durum === "x"; }).length + "/" + alt.length + "):</b><ul class=\"malt-liste\">" +
    alt.map(function (c) {
      var y = mdur(c), t = etiket(c);
      return '<li><i class="ik ' + y[0] + '" title="' + esc(y[2]) + '">' + y[1] + '</i> <a href="#" class="m-alt" data-kod="' + esc(c.kod) + '">' + esc(t.ad) + '</a> <span class="k">' + esc(c.kod) + "</span></li>";
    }).join("") + "</ul></div>";
  var TUR = { kararlar: "karar", sorunlar: "sorun", dersler: "ders" }, bag = [];
  [["kararlar", "Karar"], ["sorunlar", "Sorun"], ["dersler", "Ders"]].forEach(function (x) {
    if (a[x[0]] && a[x[0]].length) bag.push(x[1] + ": " + a[x[0]].map(function (r) { return oku(TUR[x[0]], r, esc(r)); }).join(", "));
  });
  if (bag.length) g += '<p class="sade">' + bag.join(" · ") + "</p>";
  if (m.durum !== "x" && m.durum !== "-") g += '<p class="ikinci"><button type="button" class="ikincibaslat" data-kod="' + esc(m.kod) + '" data-vurgu="birincil" title="/yh-kos gibi: maddeyi sıranın önüne alır, koşuyu başlatır; koşu sürüyorsa ilk boş yuvada başlar. Canlı bantta izlenir.">Ajan başlat</button> ' +
    '<label class="sade ikincionay" hidden><input type="checkbox" class="ikincionaykutu"> uyarıları gördüm, yine de başlat</label> <span class="ikincidurum sade" data-kod="' + esc(m.kod) + '" role="status"></span></p>';
  g += "<p>" + planDugme(m.kod) + "</p></div>";
  return g;
}

// Hat istasyonu ayrıntısı: alanın üst maddeleri (sağ panel).
function hatCekmeceHtml(veri, ana, ad) {
  var liste = (veri || {}).yol || [];
  var h = alanlar(liste).filter(function (x) { return x.ana === ana && x.ad === ad; })[0];
  if (!h) return "";
  var kodlar = {};
  h.maddeler.forEach(function (m) { kodlar[m.kod] = true; });
  var ust = h.maddeler.filter(function (m) { return !m.ust || !kodlar[m.ust]; });
  return '<aside class="cekmece"><button type="button" class="kapat" title="Kapat">×</button><div class="yol">' + esc(ana) + "</div><h3>" + esc(ad) + "</h3>" +
    '<div class="yol">' + HATAD[h.durum] + " · " + h.biten + " / " + h.toplam + " iş · %" + h.yuzde + "</div><ul>" + ust.map(function (m) {
      var d = mdur(m), e = etiket(m);
      return '<li><i class="ik ' + d[0] + '" title="' + esc(d[2]) + '">' + d[1] + '</i><div><div class="' + (e.sade ? "" : "tureme") + '">' + esc(e.ad) + '</div><span class="yol">' + esc(d[2]) + ' </span><span class="k">' + esc(m.kod) + "</span></div></li>";
    }).join("") + "</ul></aside>";
}

// Metro çekmecesi: istasyonun alt adımları düz Türkçe; kod yalnız .k içinde (varsayılan gizli).
function metroCekmeceHtml(veri, kodu) {
  var v = veri || {}, liste = v.yol || [], m = liste.filter(function (x) { return x.kod === kodu; })[0];
  if (!m) return "";
  var d = mdur(m), e = etiket(m), a = (v.ayrinti || {})[kodu] || {};
  var g = '<button type="button" class="kapat" title="Kapat">×</button><div class="yol">' + esc(m.ana || "") + " › " + esc(hatAdi(m.alan)) + "</div><h3>" + esc(e.ad) +
    '</h3><div class="yol"><i class="ik ' + d[0] + '">' + d[1] + "</i> " + d[2] + ' <span class="kodrozet">' + esc(m.kod) + "</span></div>";
  if (a.kabul) g += "<p><b>Ne bekleniyor:</b> " + esc(a.kabul) + "</p>";
  var alt = [];
  (function topla(k) {
    liste.forEach(function (c) { if (c.ust === k) { alt.push(c); topla(c.kod); } });
  })(kodu);
  g += "<ul>" + alt.map(function (c) {
    var y = mdur(c), t = etiket(c);
    return '<li><i class="ik ' + y[0] + '" title="' + esc(y[2]) + '">' + y[1] + '</i><div><div class="' + (t.sade ? "" : "tureme") + '">' + esc(t.ad) + '</div><span class="yol">' + esc(y[2]) + ' </span><span class="k">' + esc(c.kod) + "</span></div></li>";
  }).join("") + (alt.length ? "" : '<li class="yol">Alt adımı yok.</li>') + "</ul>";
  return '<aside class="cekmece">' + g + "</aside>";
}

// Ayrıntı çekmecesi: bir maddenin kabul, kanıt, bağımlılık, bağlı karar / sorun / ders bilgisi.
function cekmeceHtml(veri, kodu) {
  var v = veri || {}, m = (v.yol || []).filter(function (x) { return x.kod === kodu; })[0];
  if (!m) return "";
  var a = (v.ayrinti || {})[kodu] || {};
  var g = "<h3>" + kodDuz(m) + "</h3>";
  g += '<p class="sade">' + esc(m.alan) + " · durum " + esc(DURUM[durumAnahtar(m)] || "") + " " + esc(durumAdi(m)) + (m.ust ? " · üst " + esc(m.ust) : "") + "</p>";
  if (a.kabul) { // Kabul tik listesi (MOT-HRT-13f): ";" ile bölünür; madde bitmişse hepsi tikli
    var bitti = m.durum === "x", ogeler = String(a.kabul).split(/\s*;\s*/).filter(Boolean);
    g += '<div class="kabul"><b>Kabul:</b><ul class="tikli">' + ogeler.map(function (o) {
      return '<li><input type="checkbox" disabled' + (bitti ? " checked" : "") + "> " + esc(o) + "</li>";
    }).join("") + "</ul></div>";
  }
  [["kanit", "Kanıt"], ["onay", "Onay (kim, ne zaman, hangi sözle)"]].forEach(function (x) {
    if (a[x[0]]) g += "<p><b>" + x[1] + ":</b> " + (x[0] === "kanit" ? dosyaBagla(esc(a[x[0]])) : esc(a[x[0]])) + "</p>";
  });
  var TUR = { kararlar: "karar", sorunlar: "sorun", dersler: "ders" };
  [["bagimli", "Bağımlı"]].forEach(function (x) {
    if (a[x[0]] && a[x[0]].length) g += "<p><b>" + x[1] + ":</b> " + a[x[0]].map(esc).join(", ") + "</p>";
  });
  var gec = [["kararlar", "Karar"], ["sorunlar", "Sorun"], ["dersler", "Ders"]].filter(function (x) { return a[x[0]] && a[x[0]].length; });
  if (gec.length) g += '<div class="gecmis"><b>Karar / ders / geçmiş:</b><ul>' + gec.map(function (x) {
    return "<li>" + x[1] + ": " + a[x[0]].map(function (r) { return oku(TUR[x[0]], r, esc(r)); }).join(", ") + "</li>";
  }).join("") + "</ul></div>";
  g += "<p>" + planDugme(m.kod) + "</p>";
  if (!Object.keys(a).length) g += '<p class="sade">Ek ayrıntı yok.</p>';
  return '<aside class="cekmece">' + g + '<button type="button" class="kapat">Kapat</button></aside>';
}

// Bölüme kay (MOT-HRT-19b-2): [[not#bölüm]] tıklanınca not açılınca ilgili başlığa kayar; aynı not içi [[#bölüm]] yerinde kayar.
function bolumeKay(kok, bolum) {
  if (!kok || !bolum || !kok.querySelector) return false;
  var h = kok.querySelector('[id="b-' + bolum + '"]');
  if (!h) return false;
  if (h.scrollIntoView) h.scrollIntoView({ block: "start" });
  return true;
}
if (typeof document !== "undefined" && document.addEventListener) {
  var bekleyenBolum = "";
  document.addEventListener("click", function (e) {
    var t = /** @type {Element | null} */ (e.target);
    var a = t && t.closest ? t.closest(".nbag") : null;
    if (!a) return;
    var bolum = a.getAttribute("data-bolum") || "";
    if (!a.getAttribute("data-not")) { // aynı not içi bağ
      e.preventDefault(); e.stopPropagation();
      bolumeKay(document.getElementById("okuyucu"), bolum);
      return;
    }
    bekleyenBolum = bolum;
  }, true);
  document.addEventListener("DOMContentLoaded", function () {
    var ok = document.getElementById("okuyucu");
    if (!ok || typeof MutationObserver === "undefined") return;
    new MutationObserver(function () {
      if (bekleyenBolum && bolumeKay(ok, bekleyenBolum)) bekleyenBolum = "";
      else if (bekleyenBolum && ok.querySelector(".okuyucu")) { bekleyenBolum = ""; }
    }).observe(ok, { childList: true, subtree: true });
  });
}

// --- VAREZ HUD + Quest 3 (3B Jarvis UI) kokpit katmanı ---------------------------------------------
// Tek kaynak: hem tam harita.json hem de doğrudan `yh sor durum --json` çıktısı aynı HUD'u besler.
// Tüm ikonlar satır içi 1.5–2px SVG'dir (Brandkit §9: üretim UI'ında emoji yok).
var HUD_SVG = {
  pulse: '<circle cx="8" cy="8" r="3"/><path d="M1.5 8h2.2l1.6-4.2 2.4 8.4 1.6-4.2h5.2"/>',
  check: '<circle cx="8" cy="8" r="6.5"/><path d="M5 8.2l2 2 4-4.4"/>',
  clock: '<circle cx="8" cy="8" r="6.5"/><path d="M8 4.2v4l2.6 1.5"/>',
  hand: '<path d="M8 2.2v6M5.8 3.6v4.6M10.2 3.6v4.8M12.2 6v3.3a4.2 4.2 0 0 1-8.4 0V7.2"/>',
  alert: '<path d="M8 2L1.8 13h12.4z"/><path d="M8 6.2v3.2M8 11.4v.1"/>',
  layers: '<path d="M8 2.2L2 5.4 8 8.6 14 5.4zM2 8.4l6 3.2 6-3.2M2 11.2l6 3.2 6-3.2"/>',
  play: '<path d="M5 3.2l8 4.8-8 4.8z"/>',
  pause: '<path d="M5.5 3.5v9M10.5 3.5v9"/>',
  refresh: '<path d="M13 8a5 5 0 1 1-1.3-3.4M13 2.8v2.6h-2.6"/>',
  panel: '<rect x="2" y="2.5" width="12" height="11" rx="2"/><path d="M6.2 2.5v11"/>',
  xr: '<rect x="1.8" y="4.5" width="12.4" height="7" rx="2.5"/><path d="M6.5 11.5l1.5-2 1.5 2"/>',
  node: '<circle cx="4" cy="8" r="2"/><circle cx="12" cy="4.5" r="2"/><circle cx="12" cy="11.5" r="2"/><path d="M6 7.2l4-2M6 8.8l4 2"/>',
};

function hudSvg(ad) {
  var p = HUD_SVG[ad] || "";
  return p ? '<svg class="hud-ic hud-ic-' + ad + '" viewBox="0 0 16 16" width="18" height="18" aria-hidden="true" focusable="false">' + p + "</svg>" : "";
}

/**
 * `harita.json` ya da doğrudan `yh sor durum --json` (sema: 1) çıktısını aynı kokpit biçimine uyarlar.
 * @param {Veri} veri
 * @returns {Veri}
 */
function durumVerisiUyarla(veri) {
  var v = veri || {};
  if (v.pano || (Array.isArray(v.yol) && v.yol.length)) return v;
  if (!v.sayilar && !v.yapilan && !v.siradaki && !v.sorular) return v;
  var say = v.sayilar || {};
  var yap = Array.isArray(v.yapilan) ? v.yapilan : [];
  var sir = v.siradaki && typeof v.siradaki === "object" ? v.siradaki : null;
  var sor = Array.isArray(v.sorular) ? v.sorular : [];
  var srn = Array.isArray(v.sorunlar) ? v.sorunlar : [];
  var ilk = yap[0] ? Object.assign({ yapiliyor: true }, yap[0]) : sir;
  var yol = [];
  var gor = {};
  function ekle(m, durum) {
    if (!m || !m.kod || gor[m.kod]) return;
    gor[m.kod] = true;
    var parca = String(m.yol || "").split(/\s*›\s*/).filter(Boolean);
    yol.push({
      kod: m.kod,
      baslik: m.baslik || m.kod,
      sade: m.sade || "",
      ana: parca[0] || v.proje || "Genel",
      alan: parca[1] || parca[0] || "Genel",
      durum: durum,
      ust: "",
    });
  }
  yap.forEach(function (m) { ekle(m, "/"); });
  if (sir) ekle(sir, " ");
  sor.forEach(function (m) { ekle(m, "?"); });
  return {
    proje: v.proje || "Proje",
    uretildi: v.uretildi || "",
    serit: { dal: v.dal || (v.serit && v.serit.dal) || "", surucu: { canli: yap.length > 0, madde: ilk ? ilk.kod : "" } },
    pano: {
      simdi: ilk || null,
      siradaki: sir ? [sir] : [],
      kisiden: { sayi: Number(say.soru != null ? say.soru : sor.length) || 0, kapilar: [], sorular: sor },
      bitis: {
        yuzde: Number(v.yuzde) || 0,
        biten: Number(say.biten) || 0,
        toplam: Number(say.toplam) || 0,
        engelli: Number(say.engelli) || 0,
        kilometreler: Array.isArray(v.kilometreler) ? v.kilometreler : [],
      },
    },
    sorunlar: { acik: srn, engellenen: [], reddedilen: [], dersler: [] },
    yol: yol,
    ayrinti: v.ayrinti || {},
    alt_serit: v.alt_serit || {},
    durum_cubugu: { metin: "%" + (Number(v.yuzde) || 0) },
  };
}

function hudAktifAjan(canliD) {
  if (!canliD || !canliD.canli) return null;
  var l = Array.isArray(canliD.ajanlar) ? canliD.ajanlar : [];
  return l[0] || canliD;
}

function hudDisUzmanMi(model) {
  return /claude|opus|sonnet|haiku|codex|gpt|gemini|openai|anthropic|omniroute/i.test(String(model || ""));
}

/**
 * Fütüristik, az yazılı, Varez marka token'lı ve Quest 3 uyumlu HUD yerleşimi.
 * Detaylı notlar, onay formları, loglar ve sorunlar tıklanınca açılan kayar drawer'da (#cekmece) gösterilir.
 * @param {Veri} veri
 * @param {any} [suz]
 * @param {any} [canliD]
 * @returns {string}
 */
function hudYerlesimHtml(veri, suz, canliD) {
  var v = durumVerisiUyarla(veri), p = v.pano || {}, s = v.serit || {}, b = p.bitis || {};
  var su = s.surucu || {}, canli = !!(canliD ? canliD.canli : su.canli);
  var durak = !!((canliD && canliD.duraklatilan) || []).length;
  var y = Math.max(0, Math.min(100, Math.round(Number(b.yuzde) || 0)));
  var biten = Number(b.biten) || 0, toplam = Number(b.toplam) || 0;
  var kis = p.kisiden || {}, onaySayi = Number(kis.sayi != null ? kis.sayi : ((kis.sorular || []).length + (kis.kapilar || []).length)) || 0;
  var acikSorun = ((v.sorunlar || {}).acik || []).length;
  var engelli = Number(b.engelli) || 0;
  var R = 42, C = 2 * Math.PI * R, dolu = (C * y / 100).toFixed(1);

  // 1. Üst HUD telemetri şeridi
  var canliTon = durak ? "uyar" : canli ? "aktif" : "durgun";
  var canliEtiket = durak ? "Duraklatıldı" : canli ? "Canlı Koşu" : "Hazır";
  var ust = '<header class="hud-ust" aria-label="Varez Yol Haritası HUD">' +
    '<div class="hud-kimlik"><span class="hud-marka" aria-hidden="true">' + hudSvg("layers") + "</span>" +
    '<div class="hud-baslik-grup"><span class="hud-proje">' + esc(v.proje || "YOL HARİTASI") + "</span>" +
    (s.dal ? '<span class="hud-dal" title="Git dalı">' + esc(s.dal) + "</span>" : "") + "</div></div>" +
    '<div class="hud-rozetler">' +
    '<button type="button" class="hud-rozet hud-canli-rozet ton-' + canliTon + '" data-hud-cekmece="canli" title="Canlı akış ve ajan adımlarını aç">' +
    hudSvg(durak ? "pause" : canli ? "pulse" : "clock") + "<span>" + esc(canliEtiket) + "</span></button>" +
    '<button type="button" class="hud-rozet hud-onay-rozet' + (onaySayi ? " ton-onay" : " ton-durgun") + '" data-hud-cekmece="onay" title="Bekleyen onay ve soruları aç">' +
    hudSvg("hand") + "<span>Onay <b>" + onaySayi + "</b></span></button>" +
    (acikSorun || engelli ? '<button type="button" class="hud-rozet hud-engel-rozet ton-tehlike" data-hud-cekmece="sorun" title="Engel ve sorunları aç">' +
    hudSvg("alert") + "<span>Engel <b>" + (engelli || acikSorun) + "</b></span></button>" : "") +
    "</div>" +
    '<div class="hud-eylemler">' +
    '<button type="button" class="hud-ikon-btn yenile" title="Veriyi yenile" aria-label="Yenile">' + hudSvg("refresh") + "</button>" +
    '<button type="button" class="hud-ikon-btn hud-xr-gec" title="Quest 3 / XR dokunmatik ölçeği aç/kapat" aria-label="Quest 3 XR modu">' + hudSvg("xr") + "<span>XR</span></button>" +
    '<button type="button" class="hud-ikon-btn hud-mod-gec" data-hedef-mod="tam" title="Klasik 6 sekmeli tam panoya geç">' + hudSvg("panel") + "<span>Tam Pano</span></button>" +
    "</div></header>";

  // 2. Genel ilerleme halkası + aktif kilometre taşları
  var km = (b.kilometreler || []).slice(0, 4);
  var kmHtml = km.length ? '<ul class="hud-km-liste">' + km.map(function (x) {
    var kt = Number(x.toplam) || 0, kb = Number(x.biten) || 0, ky = kt ? Math.min(100, Math.round(100 * kb / kt)) : 0;
    var tam = kt > 0 && kb >= kt;
    return '<li class="hud-km' + (tam ? " tam" : kb > 0 ? " yolda" : "") + '"><div class="hud-km-ust"><span class="hud-km-ad">' +
      esc(x.ad) + '</span><span class="hud-km-say">' + kb + "/" + kt + '</span></div><span class="hud-km-iz"><i style="width:' + ky + '%"></i></span></li>';
  }).join("") + "</ul>" : '<p class="hud-bos-not">Aktif kilometre taşı tanımlı değil.</p>';

  var ilerlemeKart = '<section class="kutu panel hud-kart hud-ilerleme-kart" data-panel="ilerleme">' +
    '<div class="hud-kart-ust"><span class="hud-etiket">' + hudSvg("check") + "GENEL İLERLEME</span>" +
    '<span class="hud-meta">' + biten + " / " + toplam + "</span></div>" +
    '<div class="hud-ilerleme-govde"><svg class="hud-halka" viewBox="0 0 100 100" role="progressbar" aria-label="Genel ilerleme" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + y + '">' +
    '<defs><linearGradient id="vzProg" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="var(--vz-cyan-500,#16C8FF)"/><stop offset="100%" stop-color="var(--vz-blue-500,#247BFF)"/></linearGradient></defs>' +
    '<circle class="hud-halka-iz" cx="50" cy="50" r="' + R + '"/>' +
    '<circle class="hud-halka-dolu" cx="50" cy="50" r="' + R + '" stroke="url(#vzProg)" stroke-dasharray="' + dolu + " " + C.toFixed(1) + '" transform="rotate(-90 50 50)"/>' +
    '<text x="50" y="55" text-anchor="middle" class="hud-halka-yazi">%' + y + "</text></svg>" +
    '<div class="hud-km-kutu">' + kmHtml + "</div></div></section>";

  // 3. Şu anki iş (Odak kartı)
  var bk = buradaKod(v, canliD);
  var simdiMadde = (p.simdi && (!bk || p.simdi.kod === bk) ? p.simdi : null) || (v.yol || []).filter(function (m) { return m.kod === bk; })[0] || p.simdi || (p.siradaki || [])[0] || null;
  var ajan = hudAktifAjan(canliD);
  var ajanModel = ajan && ajan.model ? String(ajan.model) : "";
  var odakAd = simdiMadde ? etiket(simdiMadde).ad : "Şu an aktif görev yok";
  var odakAlt = ajan && ajan.arac ? ("Son araç: " + ajan.arac + (ajan.adim ? " · " + ajan.adim + " adım" : "")) :
    (simdiMadde && simdiMadde.alan ? hatAdi(simdiMadde.alan) : (b.tahmin && b.tahmin.metin ? "Tahmin: " + b.tahmin.metin : "Sıradaki iş hazır"));
  var odakAksiyon = durak ? '<button type="button" class="hud-btn hud-btn-birincil devam" data-kod="' + esc((canliD.duraklatilan[0] || {}).kod || bk || "") + '">' + hudSvg("play") + "<span>Devam Et</span></button>"
    : canli && bk ? '<button type="button" class="hud-btn hud-btn-ikincil duraklat" data-kod="' + esc(bk) + '">' + hudSvg("pause") + "<span>Duraklat</span></button>"
    : '<button type="button" class="hud-btn hud-btn-birincil kosbaslat">' + hudSvg("play") + "<span>Koşuyu Başlat</span></button>";

  var odakKart = '<section class="kutu panel hud-kart hud-odak' + (canli ? " aktif" : "") + '" data-panel="durum">' +
    '<div class="hud-kart-ust"><span class="hud-etiket">' + hudSvg("pulse") + "ŞU ANKİ İŞ</span>" +
    (ajanModel ? '<span class="hud-model' + (hudDisUzmanMi(ajanModel) ? " uzman" : "") + '">' + esc(ajanModel) + "</span>" :
      (bk ? '<span class="hud-kod-cip">' + esc(bk) + "</span>" : "")) + "</div>" +
    '<div class="hud-odak-ad" title="' + esc(simdiMadde ? simdiMadde.baslik || odakAd : "") + '">' + esc(odakAd) + "</div>" +
    '<div class="hud-odak-alt">' + esc(odakAlt) + "</div>" +
    '<div class="hud-odak-eylem">' +
    (simdiMadde && simdiMadde.kod ? '<button type="button" class="hud-btn hud-btn-ikincil hud-madde-ac" data-kod="' + esc(simdiMadde.kod) + '">' + hudSvg("node") + "<span>Detay</span></button>" : "") +
    odakAksiyon + "</div></section>";

  // 4. Bekleyen onay / soru kartı (tıklanınca drawer açılır)
  var ilkSoru = (kis.sorular || [])[0] || (kis.kapilar || [])[0] || null;
  var soruOniz = ilkSoru ? soruTemiz(ilkSoru) : "Bekleyen karar veya onay yok.";
  var onayKart = '<section class="kutu panel hud-kart hud-onay-kart' + (onaySayi ? " dikkat" : "") + '" data-panel="beklenen">' +
    '<div class="hud-kart-ust"><span class="hud-etiket">' + hudSvg("hand") + "BEKLEYEN ONAY</span>" +
    '<span class="hud-sayac' + (onaySayi ? " ton-onay" : "") + '">' + onaySayi + "</span></div>" +
    '<div class="hud-onizleme">' + esc(soruOniz) + "</div>" +
    '<div class="hud-kart-alt"><button type="button" class="hud-btn' + (onaySayi ? " hud-btn-onay" : " hud-btn-ikincil") + '" data-hud-cekmece="onay">' +
    hudSvg("hand") + "<span>" + (onaySayi ? "Onayları Aç (" + onaySayi + ")" : "Geçmişi Gör") + "</span></button></div></section>";

  // 5. Engeller & sağlık kartı (tıklanınca drawer açılır)
  var ilkSorun = ((v.sorunlar || {}).acik || [])[0] || null;
  var sorunOniz = ilkSorun ? sorunBaslik(ilkSorun.baslik) : "Açık engel veya kritik sorun yok.";
  var sorunKart = '<section class="kutu panel hud-kart hud-sorun-kart' + (acikSorun || engelli ? " tehlike" : " saglikli") + '" data-panel="sorunlar">' +
    '<div class="hud-kart-ust"><span class="hud-etiket">' + hudSvg(acikSorun || engelli ? "alert" : "check") + "SAĞLIK VE ENGEL</span>" +
    '<span class="hud-sayac' + (acikSorun || engelli ? " ton-tehlike" : " ton-ok") + '">' + (acikSorun || engelli ? acikSorun + " açık" : "Temiz") + "</span></div>" +
    '<div class="hud-onizleme">' + esc(sorunOniz) + "</div>" +
    '<div class="hud-kart-alt"><button type="button" class="hud-btn hud-btn-ikincil" data-hud-cekmece="sorun">' +
    hudSvg(acikSorun || engelli ? "alert" : "layers") + "<span>" + (acikSorun ? "Engelleri İncele" : "Dersler ve Kayıt") + "</span></button></div></section>";

  // 6. Görsel düğüm / soy ağacı + alt sırada çipleri
  var siradaki = (p.siradaki || []).filter(function (m) { return m && m.kod && m.kod !== bk; }).slice(0, 2);
  var siraCip = siradaki.length ? '<div class="hud-sira-serit"><span class="hud-etiket-sm">SIRADA</span>' + siradaki.map(function (m) {
    return '<button type="button" class="hud-sira-cip hud-madde-ac" data-kod="' + esc(m.kod) + '">' + esc(etiket(m).ad) + "</button>";
  }).join("") + "</div>" : "";

  var agacKart = '<section class="kutu panel hud-agac" data-panel="yol">' +
    '<div class="hud-kart-ust"><span class="hud-etiket">' + hudSvg("node") + "GÖRSEL DÜĞÜM VE SOY AĞACI</span>" +
    '<span class="hud-meta">Detay için düğüme tıkla</span></div>' +
    '<div class="kgovde metro-kolon hud-yol" id="yol"></div>' + siraCip + "</section>";

  return ust + '<div class="pano hud-pano" id="pano">' + ilerlemeKart + odakKart + onayKart + sorunKart + agacKart + "</div>";
}

/**
 * HUD kayar pencere (drawer) içeriği: onaylar, canlı akış / loglar, sorunlar ve dersler.
 * @param {Veri} veri
 * @param {string} tur "onay" | "canli" | "sorun" | "madde"
 * @param {any} [canliD]
 * @param {string} [kod]
 * @returns {string}
 */
function hudDrawerHtml(veri, tur, canliD, kod) {
  var v = durumVerisiUyarla(veri), p = v.pano || {}, baslik = "", ic = "";
  if (tur === "onay") {
    baslik = "Bekleyen Onay ve Sorular";
    ic = beklenen(p, v);
  } else if (tur === "canli") {
    baslik = "Canlı Akış ve Operasyon";
    ic = '<div id="canlibant">' + operasyonHtml(OP_MODEL, canliD, Date.now() / 1000, v, OP_HATA) + "</div>" +
      ((v.serit || {}).ekip ? makinelerPanel(v, canliD) : "");
  } else if (tur === "sorun") {
    baslik = "Engeller, Hatalar ve Dersler";
    ic = sorunPanel(v);
  } else if (tur === "madde" && kod) {
    baslik = "Görev Ayrıntısı";
    ic = maddeAciklamaHtml(v, kod) || cekmeceHtml(v, kod);
  } else {
    return "";
  }
  return '<aside class="cekmece hud-cekmece" role="dialog" aria-label="' + esc(baslik) + '">' +
    '<header class="hud-cekmece-ust"><h3>' + esc(baslik) + '</h3><button type="button" class="kapat hud-kapat" title="Kapat (Esc)" aria-label="Kapat">×</button></header>' +
    '<div class="hud-cekmece-govde">' + ic + "</div></aside>";
}

if (typeof module !== "undefined") module.exports = { durumVerisiUyarla: durumVerisiUyarla, hudSvg: hudSvg, hudYerlesimHtml: hudYerlesimHtml, hudDrawerHtml: hudDrawerHtml, islerPanel: islerPanel, depolarPanel: depolarPanel, bilgiPanel: bilgiPanel, araclarPanel: araclarPanel, modellerPanel: modellerPanel, ayarlarPanel: ayarlarPanel, grafikPanel: grafikPanel, grafikOgeler: grafikOgeler, grafikBaglar: grafikBaglar, grafikSec: grafikSec, grafikAg: grafikAg, grafikUygula: grafikUygula, grafKutuphaneYukle: grafKutuphaneYukle, genelPanel: genelPanel, projelerPanel: projelerPanel, projeSecYap: projeSecYap, vsBag: vsBag, makinelerPanel: makinelerPanel, uzakDugme: uzakDugme, gezintiYeni: gezintiYeni, gezintiBagla: gezintiBagla, gezintiGeri: gezintiGeri, gezintiIleri: gezintiIleri, gezintiSonuc: gezintiSonuc, komutlarHtml: komutlarHtml, sekmeYap: sekmeYap, SEKMELER: SEKMELER, panelSekme: panelSekme, yerlesimHtml: yerlesimHtml, buradaKod: buradaKod, PANELLER: PANELLER, panelKayit: panelKayit, panelBul: panelBul, ekoSemaUyari: ekoSemaUyari, EKO_SEMA_BEKLENEN: EKO_SEMA_BEKLENEN, panelGenislik: panelGenislik, metroAgacHtml: metroAgacHtml, maddeAciklamaHtml: maddeAciklamaHtml, canliBantHtml: canliBantHtml, operasyonHtml: operasyonHtml, opModelYap: opModelYap, opFiltreYap: opFiltreYap, opMakine: opMakine, opAjan: opAjan, opTest: opTest, opGunluk: opGunluk, opKuyruk: opKuyruk, opMakineDugmeleri: opMakineDugmeleri, opGenelDugmeleri: opGenelDugmeleri, beklemeHtml: beklemeHtml, sorunBaslik: sorunBaslik, soruTemiz: soruTemiz, cevaplananHtml: cevaplananHtml, beyinVarYap: beyinVarYap, ustSerit: ustSerit, mdCiz: mdCiz, bagSlug: bagSlug, bolumeKay: bolumeKay, araSonucHtml: araSonucHtml, okuyucuHtml: okuyucuHtml, geriHtml: geriHtml, sonBakisHtml: sonBakisHtml, suzgecHtml: suzgecHtml, kokpitHtml: kokpitHtml, yolHtml: yolHtml, metroHtml: metroHtml, metroHatHtml: metroHatHtml, hatCekmeceHtml: hatCekmeceHtml, metroCekmeceHtml: metroCekmeceHtml, cekmeceHtml: cekmeceHtml, toplamaPanel: toplamaPanel, esc: esc, dosyaBagla: dosyaBagla, dosyaAc: dosyaAc, kosuSonu: kosuSonu, maddeHtml: maddeHtml, hatAdi: hatAdi };
if (typeof window !== "undefined") {
  // Sayfa betikleri bu adları window üzerinden çağırır; w: tipli olmayan window (yeni genel ad açılmaz).
  (function (w) {
    w.durumVerisiUyarla = durumVerisiUyarla;
    w.hudYerlesimHtml = hudYerlesimHtml;
    w.hudDrawerHtml = hudDrawerHtml;
    w.araSonucHtml = araSonucHtml;
    w.canliBantHtml = canliBantHtml;
    w.operasyonHtml = operasyonHtml;
    w.opModelYap = opModelYap;
    w.opFiltreYap = opFiltreYap;
    w.opOnce = opOnce;
    w.sureYaz = sure;
    w.metroAgacHtml = metroAgacHtml;
    w.maddeAciklamaHtml = maddeAciklamaHtml;
    w.buradaKod = buradaKod;
    w.hatAdi = hatAdi;
    w.PANELLER = PANELLER;
    w.panelGenislik = panelGenislik;
    w.beyinVarYap = beyinVarYap;
    w.kokpitHtml = kokpitHtml;
    w.yerlesimHtml = yerlesimHtml;
    w.sekmeYap = sekmeYap;
    w.sonBakisHtml = sonBakisHtml;
    w.yolHtml = yolHtml;
    w.metroHtml = metroHtml;
    w.metroHatHtml = metroHatHtml;
    w.hatCekmeceHtml = hatCekmeceHtml;
    w.metroCekmeceHtml = metroCekmeceHtml;
    w.suzgecHtml = suzgecHtml;
    w.cekmeceHtml = cekmeceHtml;
  })(/** @type {any} */ (window));
}
