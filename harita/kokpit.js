// Kokpit: harita.json'dan altı kutu (F-0012, MOT-HRT-2a). Düz JS, ağsız, bağımlılıksız.
// kokpitHtml(veri) saf işlevdir (DOM'a dokunmaz): node ile sınanır, sayfa ve VS Code paneli aynısını kullanır.
"use strict";

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}

function kutu(sinif, baslik, govde) {
  return '<section class="kutu ' + sinif + '"><h3>' + esc(baslik) + "</h3>" + govde + "</section>";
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

function kodDuz(m) {
  return '<b class="kod">' + esc(m.kod) + "</b> " + esc(m.baslik);
}

function kaldik(p) {
  var k = p.kaldigimiz_yer, s = p.simdi, g = "";
  if (k) {
    g += "<p>" + (k.kapandi ? "Son iş kapandı: " : "Son iş KAPANMADI: ") + kod(k) + "</p>";
    if (!k.kapandi && k.kabul) g += '<p class="sade">Kabul: ' + esc(k.kabul) + "</p>";
    if (k.kalan && k.kalan.length) g += "<p>Kalan: " + k.kalan.map(esc).join(", ") + "</p>";
  } else g += "<p>Henüz kapanan iş yok.</p>";
  if (s) g += "<p>" + (s.yapiliyor ? "Şimdi yapılıyor: " : "Şimdi: ") + kod(s) + "</p>";
  var d = p.son_devir;
  if (d && d.yaz) g += '<p class="sade">Devir: <code>' + esc(d.yaz) + "</code></p>";
  var c = p.commitlenmemis;
  if (c && c.sayi) g += '<p class="sade">Commit\'lenmemiş: ' + esc(c.sayi) + " dosya" +
    (c.sahipsiz && c.sahipsiz.length ? ", sahipsiz " + esc(c.sahipsiz.length) : "") + "</p>";
  return kutu("kaldik", "Nerede kaldık", g);
}

function sirada(p) {
  var l = (p.siradaki || []).map(kod);
  return kutu("sirada", "Sırada", l.length ? liste(l) : "<p>Sırada iş yok.</p>");
}

// Panelden cevap (MOT-HRT-3e): düğmeler data-tur (kapi | soru), data-kod, data-yanit taşır; söz kutusu .soz.
function dugme(tur, kod, yanit, ad) {
  return '<button type="button" class="cevap" data-tur="' + esc(tur) + '" data-kod="' + esc(kod) + '" data-yanit="' +
    esc(yanit) + '">' + esc(ad) + "</button>";
}

function cevapSatiri(tur, kod, secenekler) {
  if (!kod) return "";
  var d = (secenekler || []).map(function (s) { return dugme(tur, kod, s, s); });
  if (!d.length) d.push(dugme(tur, kod, "onay", "Onay"));
  d.push(dugme(tur, kod, "ret", "Ret"));
  return ' <span class="cevapsatir"><input type="text" class="soz" placeholder="Sözün (isteğe bağlı)"> ' + d.join(" ") + "</span>";
}

function beklenen(p) {
  var k = p.kisiden || { sayi: 0, kapilar: [], sorular: [] }, o = [];
  (k.kapilar || []).forEach(function (m) { o.push(kod(m) + ' <span class="sade">(' + esc(m.neden) + ")</span>" + cevapSatiri("kapi", m.kod, [])); });
  (k.sorular || []).forEach(function (q) {
    o.push(esc(q.soru) + ((q.secenek || []).length ? " [" + q.secenek.map(esc).join(" / ") + "]" : "") +
      (q.oneri ? " · öneri: " + esc(q.oneri) : "") + cevapSatiri("soru", q.kod, q.secenek));
  });
  return kutu("beklenen", "Senden beklenen (" + (k.sayi || 0) + ")", o.length ? liste(o) : "<p>Senden beklenen yok.</p>");
}

function sorunlar(v) {
  var s = v.sorunlar || {}, acik = s.acik || [];
  var o = acik.map(function (x) { return ac("sorun", x.id, "<b>" + esc(x.id) + "</b>") + " " + esc(x.baslik); });
  var g = o.length ? liste(o) : "<p>Açık sorun yok.</p>";
  if ((s.engellenen || []).length) g += "<p>Engellenen: " + s.engellenen.map(esc).join(", ") + "</p>";
  return kutu("sorunlar", "Sorunlar (" + acik.length + ")", g);
}

function hatalar(v) {
  var s = v.sorunlar || {}, o = [];
  (s.reddedilen || []).slice(0, 5).forEach(function (r) {
    o.push("Ret " + kod(r.madde) + ' <span class="sade">' + esc(String(r.neden || "").slice(0, 120)) + "</span>");
  });
  (s.dersler || []).slice(0, 3).forEach(function (d) {
    o.push(ac("ders", d.baslik, "Ders: " + esc(d.baslik)) + (d.cozum ? ' <span class="sade">→ ' + esc(String(d.cozum).slice(0, 120)) + "</span>" : ""));
  });
  var bas = "Yolda çıkan hatalar (ret " + (s.reddedilen_sayi || 0) + ", ders " + (s.ders_sayi || 0) + ")";
  return kutu("hatalar", bas, o.length ? liste(o) : "<p>Yolda çıkan hata yok.</p>");
}

function bitis(p) {
  var b = p.bitis;
  if (!b) return kutu("bitis", "Bitiş", "<p>Veri yok.</p>");
  var y = Math.max(0, Math.min(100, b.yuzde || 0));
  var g = '<div class="cubuk" role="progressbar" aria-valuenow="' + y + '"><i style="width:' + y + '%"></i></div>' +
    "<p>%" + y + " (" + esc(b.biten) + " / " + esc(b.toplam) + ")</p>";
  if (b.tahmin) g += "<p>Tahmini bitiş: " + esc(b.tahmin.metin) + "</p>";
  var km = b.kilometreler || [];
  if (km.length) g += liste(km.map(function (x) {
    var tam = x.biten >= x.toplam;
    return '<span class="kk' + (tam ? " tam" : "") + '">' + (tam ? "☑" : "☐") + "</span> " +
      esc(x.ad) + " " + esc(x.biten) + "/" + esc(x.toplam);
  }));
  else if (b.kilometre_onerisi && b.kilometre_onerisi.soru) g += '<p class="sade">' + esc(b.kilometre_onerisi.soru) + "</p>";
  return kutu("bitis", "Bitiş", g);
}

// Son bakışından beri (MOT-HRT-3f): ozet = {zaman, biten:[{kod,baslik}], sorun:[{id,baslik}], ders:[{baslik}]}; boşsa şerit yok.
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
  var k = [["/yh", "kaldığın yerden sürer, sıradaki adımı söyler"], ["/yh-kur", "bu projeye yh kurar"],
    ["yh ekle", "haritaya iş ekler"], ["yh goster &lt;ID&gt;", "bir işin ayrıntısını gösterir"]];
  return '<section class="basla"><h3>Buradan başla</h3>' + ilk +
    liste(k.map(function (x) { return "<code>" + x[0] + "</code> " + esc(x[1]); })) + "</section>";
}

function kokpitHtml(veri) {
  var v = veri || {}, p = v.pano || {};
  return '<div class="kokpit">' + basla(v) + [kaldik(p), sirada(p), beklenen(p), sorunlar(v), hatalar(v), bitis(p)].join("") + "</div>";
}

// Yol (MOT-HRT-2b): alan başına bir dal şeridi; ilerleme, Buradasın, biten dallar katlı.
var DURUM = { "x": "☑", " ": "☐", "/": "◐", "?": "?", "!": "!", "-": "–" };
var BITTI = "x-";

function maddeHtml(m, cocuk, burada) {
  var kendi = '<button type="button" class="mad" data-kod="' + esc(m.kod) + '">' + (DURUM[m.durum] || "☐") +
    " " + kodDuz(m) + "</button> " + ac("madde", m.kod, "↗") + (m.kod === burada ? ' <span class="burada">◀ Buradasın</span>' : "");
  return "<li>" + kendi + (cocuk ? "<ul>" + cocuk + "</ul>" : "") + "</li>";
}

function suzgecVar(z) { return !!(z && (z.q || z.durum || z.dal)); }

function eslesir(m, z) {
  var q = String(z.q || "").trim().toLowerCase();
  if (q && (m.kod + " " + m.baslik).toLowerCase().indexOf(q) < 0) return false;
  if (z.durum && m.durum !== z.durum) return false;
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
  var durumlar = Object.keys(DURUM).map(function (k) { return [k, DURUM[k] + " " + k]; });
  var anahtar = Object.keys(DURUM).map(function (k) {
    return '<span class="d-' + (k === " " ? "bos" : esc(k)) + '">' + DURUM[k] + "</span>";
  }).join(" ");
  return '<div class="suzgec"><input type="search" class="f-q" placeholder="Ara: kimlik ya da başlık" value="' + esc(s.q || "") + '">' +
    sec("f-durum", s.durum, durumlar) + sec("f-dal", s.dal, alanlar.map(function (a) { return [a, a]; })) +
    '<button type="button" class="tema">Tema</button><span class="anahtar sade">Renk anahtarı: ' + anahtar +
    ' <span class="burada">Buradasın</span></span></div>';
}

function yolHtml(veri, suz) {
  var v = veri || {}, liste = v.yol || [], burada = ((v.pano || {}).simdi || {}).kod;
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

// Ayrıntı çekmecesi: bir maddenin kabul, kanıt, bağımlılık, bağlı karar / sorun / ders bilgisi.
function cekmeceHtml(veri, kodu) {
  var v = veri || {}, m = (v.yol || []).filter(function (x) { return x.kod === kodu; })[0];
  if (!m) return "";
  var a = (v.ayrinti || {})[kodu] || {};
  var g = "<h3>" + kodDuz(m) + "</h3>";
  g += '<p class="sade">' + esc(m.alan) + " · durum " + esc(DURUM[m.durum] || m.durum) + (m.ust ? " · üst " + esc(m.ust) : "") + "</p>";
  [["kabul", "Kabul"], ["kanit", "Kanıt"], ["onay", "Onay (kim, ne zaman, hangi sözle)"]].forEach(function (x) {
    if (a[x[0]]) g += "<p><b>" + x[1] + ":</b> " + esc(a[x[0]]) + "</p>";
  });
  var TUR = { kararlar: "karar", sorunlar: "sorun", dersler: "ders" };
  [["bagimli", "Bağımlı"], ["kararlar", "Kararlar"], ["sorunlar", "Sorunlar"], ["dersler", "Dersler"]].forEach(function (x) {
    if (a[x[0]] && a[x[0]].length) g += "<p><b>" + x[1] + ":</b> " + a[x[0]].map(function (r) {
      return TUR[x[0]] ? ac(TUR[x[0]], r, esc(r)) : esc(r);
    }).join(", ") + "</p>";
  });
  if (!Object.keys(a).length) g += '<p class="sade">Ek ayrıntı yok.</p>';
  return '<aside class="cekmece">' + g + '<button type="button" class="kapat">Kapat</button></aside>';
}

if (typeof module !== "undefined") module.exports = { sonBakisHtml: sonBakisHtml, suzgecHtml: suzgecHtml, kokpitHtml: kokpitHtml, yolHtml: yolHtml, cekmeceHtml: cekmeceHtml, esc: esc };
if (typeof window !== "undefined") {
  window.kokpitHtml = kokpitHtml;
  window.sonBakisHtml = sonBakisHtml;
  window.yolHtml = yolHtml;
  window.suzgecHtml = suzgecHtml;
  window.cekmeceHtml = cekmeceHtml;
}
