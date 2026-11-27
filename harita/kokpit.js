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

function eylem(ad, komut, etiket) {
  return '<button type="button" class="eylem" data-eylem="' + esc(ad) + '" data-komut="' + esc(komut) + '">' + esc(etiket) + "</button>";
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
  var u = p.surucu;
  if (u && u.canli) g += '<p class="sade">Gece sürücüsü çalışıyor' + (u.madde ? ": " + esc(u.madde) : "") +
    (u.bekleyen ? ", sırada " + esc(u.bekleyen) + " yazı" : "") + "</p>";
  if (u && u.hatali) g += '<p class="sade">Uygulanamayan yazı: ' + esc(u.hatali) + " (sorun açıldı)</p>";
  var sd = (d && d.surdur) || (s && s.kod) || (k && k.siradaki) || "";
  if (k || s || d) g += "<p>" + eylem("surdur", "/yh" + (sd ? " " + sd : ""), "Sürdür") + "</p>";
  var dal = ((v || {}).serit || {}).dal || "";
  if (String(dal).indexOf("yh/gece-") === 0) g += '<p class="sade">Gece dalı: <code>' + esc(dal) + "</code> " + eylem("incele", dal, "İncele") + "</p>";
  return kutu("kaldik", "Nerede kaldık", g);
}

function sirada(p) {
  var l = (p.siradaki || []).slice(0, 5).map(kod);
  return kutu("sirada", "Sırada" + (l.length ? " (" + l.length + ")" : ""), l.length ? liste(l) : "<p>Sırada iş yok.</p>");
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
    a.map(function (x) { return esc(x.kod) + " " + esc(x.baslik); }).join(" · ") + (n > a.length ? " …" : "") + "</div>";
}

function beklenen(p, v) {
  var k = p.kisiden || { sayi: 0, kapilar: [], sorular: [] }, o = [];
  (k.kapilar || []).forEach(function (m) { o.push(kod(m) + ' <span class="sade">(' + esc(m.neden) + ")</span>" + cevapSatiri("kapi", m.kod, [])); });
  (k.sorular || []).forEach(function (q) {
    o.push(esc(q.soru) + ((q.secenek || []).length ? " [" + q.secenek.map(esc).join(" / ") + "]" : "") +
      (q.oneri ? " · öneri: " + esc(q.oneri) : "") + cevapSatiri("soru", q.kod, q.secenek) + istekSatiri(v, "soru", q.kod) + atlananSatiri(q));
  });
  (k.onden || []).forEach(function (m) {
    o.push("Önceden: " + kod(m) + ' <span class="sade">(' + esc(m.neden) + "; " + esc(m.bekleme) + ")</span> " + esc(m.soru) +
      (m.oneri ? " · öneri: " + esc(m.oneri) : "") + cevapSatiri("onden", m.kod, []) + atlananSatiri(m));
  });
  return kutu("beklenen", "Senden beklenen (" + (k.sayi || 0) + ")", o.length ? liste(o) : "<p>Senden beklenen yok.</p>");
}

function sorunlar(v) {
  var s = v.sorunlar || {}, acik = s.acik || [];
  var o = acik.map(function (x) { return ac("sorun", x.id, "<b>" + esc(x.id) + "</b>") + " " + esc(x.baslik) + istekSatiri(v, "sorun", x.id); });
  var g = o.length ? liste(o) : "<p>Açık sorun yok.</p>";
  if ((s.engellenen || []).length) g += "<p>Engellenen: " + s.engellenen.map(esc).join(", ") + "</p>";
  return kutu("sorunlar", "Sorunlar (" + acik.length + ")", g);
}

function hatalar(v) {
  var s = v.sorunlar || {}, o = [];
  (s.reddedilen || []).slice(0, 5).forEach(function (r) {
    o.push("Ret " + kod(r.madde) + ' <span class="sade">' + esc(String(r.neden || "").slice(0, 120)) + "</span>" + istekSatiri(v, "hata", r.madde && r.madde.kod));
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
  return '<div class="kokpit">' + basla(v) + [kaldik(p, v), sirada(p), beklenen(p, v), sorunlar(v), hatalar(v), bitis(p)].join("") + "</div>";
}

// Yerleşim (MOT-HRT-13b): üst şerit, altı kart ızgarası, sağ ayrıntı, alt şerit. Metro görünümü ayrı sekmede kalır.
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
  var dallar = (s.dallar || []).map(function (d) { return [d.ad, d.ad + " (" + d.biten + "/" + d.toplam + ")"]; });
  var renk = (s.renkler || []).map(function (r) {
    return '<span class="renk r-' + esc(r.kod) + '"><i></i>' + esc(r.ad) + " <b>" + r.sayi + "</b></span>";
  }).join("");
  var hap = '<span class="hap ' + (su.canli ? "canli" : "durdu") + '" title="Gece sürücüsü">Gece sürücüsü: ' + (su.canli ? "Canlı" : "Durdu") + (su.madde ? " · " + esc(su.madde) : "") + "</span>";
  return '<header class="ust">' + dal + sec("f-durum", "Durum", "Tüm durumlar", f.durum || "", durumlar) +
    sec("f-dal", "Dal", "Tüm dallar", f.dal || "", dallar) +
    '<span class="renkler" aria-label="Renk anahtarı">' + renk + '</span><button type="button" class="tema" title="Açık / koyu tema">Tema</button>' + hap +
    (c.metin ? '<span class="sade">' + esc(c.metin) + "</span>" : "") + "</header>";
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
  var kar = (a.son_kararlar || []).map(function (k) { return "<li>" + esc(k.id) + " " + esc(k.soru) + " → " + esc(k.cevap) + "</li>"; }).
    join("");
  var r = a.gece_raporu || {};
  var gece = r.var ? (r.ozet || []).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") : '<li class="sade">Gece raporu yok.</li>';
  var lim = (a.limitler || []).map(function (l) {
    var hl = [l.bes_saat ? limitHalka("5 saat", l.bes_saat) : "", l.hafta ? limitHalka("hafta", l.hafta) : ""].join("");
    return '<li class="hesap"><b>' + esc(l.hesap) + "</b>" + hl + (l.bayat ? ' <span class="bayat">(bayat)</span>' : "") + "</li>";
  }).join("");
  function b(ad, ic, sinif, son) {
    return '<section class="kutu"><h3>' + ad + "</h3><ul" + (sinif ? ' class="' + sinif + '"' : "") + ">" + (ic || '<li class="sade">Yok.</li>') + "</ul>" + (son || "") + "</section>";
  }
  return '<footer class="alt-serit">' + b("Son 7 gün", gun, "yedi", ozet) + b("Son kararlar", kar) + b("Gece raporu", gece) + b("Limitler", lim, "limitler") + "</footer>";
}

function yerlesimHtml(veri, z) {
  var v = veri || {}, p = v.pano || {};
  var kartlar = [kaldik(p, v), sirada(p), beklenen(p, v), sorunlar(v), hatalar(v), bitis(p)].join("");
  return ustSerit(v, z) + '<div class="yerlesim"><main class="kartlar">' + basla(v) + kartlar +
    '</main><aside class="ayrinti" id="ayrinti"><p class="sade">Bir maddeye tıkla: ayrıntısı burada açılır.</p></aside></div>' + altSerit(v);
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
    (DURUM[durumAnahtar(m)] || "☐") + " " + kodDuz(m) + "</button> " + ac("madde", m.kod, "↗") +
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

function metroHtml(veri, suz) {
  var v = veri || {}, liste = v.yol || [], burada = ((v.pano || {}).simdi || {}).kod;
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

// Metro çekmecesi: istasyonun alt adımları düz Türkçe; kod yalnız .k içinde (varsayılan gizli).
function metroCekmeceHtml(veri, kodu) {
  var v = veri || {}, liste = v.yol || [], m = liste.filter(function (x) { return x.kod === kodu; })[0];
  if (!m) return "";
  var d = mdur(m), e = etiket(m), a = (v.ayrinti || {})[kodu] || {};
  var g = '<button type="button" class="kapat" title="Kapat">×</button><div class="yol">' + esc(m.ana || "") + " › " + esc(hatAdi(m.alan)) + "</div><h3>" + esc(e.ad) +
    '</h3><div class="yol"><i class="ik ' + d[0] + '">' + d[1] + "</i> " + d[2] + ' <span class="k">' + esc(m.kod) + "</span></div>";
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
    if (a[x[0]]) g += "<p><b>" + x[1] + ":</b> " + esc(a[x[0]]) + "</p>";
  });
  var TUR = { kararlar: "karar", sorunlar: "sorun", dersler: "ders" };
  [["bagimli", "Bağımlı"]].forEach(function (x) {
    if (a[x[0]] && a[x[0]].length) g += "<p><b>" + x[1] + ":</b> " + a[x[0]].map(esc).join(", ") + "</p>";
  });
  var gec = [["kararlar", "Karar"], ["sorunlar", "Sorun"], ["dersler", "Ders"]].filter(function (x) { return a[x[0]] && a[x[0]].length; });
  if (gec.length) g += '<div class="gecmis"><b>Karar / ders / geçmiş:</b><ul>' + gec.map(function (x) {
    return "<li>" + x[1] + ": " + a[x[0]].map(function (r) { return ac(TUR[x[0]], r, esc(r)); }).join(", ") + "</li>";
  }).join("") + "</ul></div>";
  g += '<p>' + ac("madde", m.kod, "VS Code'da aç").replace('class="ac"', 'class="ac vsac"') + "</p>";
  if (!Object.keys(a).length) g += '<p class="sade">Ek ayrıntı yok.</p>';
  return '<aside class="cekmece">' + g + '<button type="button" class="kapat">Kapat</button></aside>';
}

if (typeof module !== "undefined") module.exports = { yerlesimHtml: yerlesimHtml, sonBakisHtml: sonBakisHtml, suzgecHtml: suzgecHtml, kokpitHtml: kokpitHtml, yolHtml: yolHtml, metroHtml: metroHtml, metroCekmeceHtml: metroCekmeceHtml, cekmeceHtml: cekmeceHtml, esc: esc };
if (typeof window !== "undefined") {
  window.kokpitHtml = kokpitHtml;
  window.yerlesimHtml = yerlesimHtml;
  window.sonBakisHtml = sonBakisHtml;
  window.yolHtml = yolHtml;
  window.metroHtml = metroHtml;
  window.metroCekmeceHtml = metroCekmeceHtml;
  window.suzgecHtml = suzgecHtml;
  window.cekmeceHtml = cekmeceHtml;
}
