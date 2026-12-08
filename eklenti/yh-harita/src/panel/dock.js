// dockview yerleşimi (EKO-KPT-2a): #pano içindeki paneller sürüklenir, sekmelenir, boyutlanır bölmelere taşınır.
// Yalnız VS Code panelinde yüklenir; kütüphane yoksa ya da ekran darsa false döner, eski akış yerleşimi sürer.
// Görünen panel bölmeye taşınır, gizli panel #pano'da kalır: #yol, #ayrinti, #canlibant her zaman belgede durur.
(function (g) {
  "use strict";
  var api = null, pano = null, duzen = null, kutular = {}, zaman = 0, boyutBekle = false;
  // MOT-HRT-55: Pano sekmesinde yalnız ana paneller kalır; eski (bütün panelli) kayıt yeni düzene taşınmaz
  var SURUM = 2;

  var CSS = ".pano.dock{display:block;position:relative}" +
    ".pano.dock .dv-yh>.panel{width:100%!important;height:100%!important;max-width:none;box-sizing:border-box;margin:0;" +
    "display:flex;flex-direction:column;overflow:auto;border-radius:0;box-shadow:none;animation:none}" +
    ".pano.dock .dv-yh{height:100%;overflow:hidden}.pano.dock .dv-yh>.panel>.kgovde{flex:1 1 auto;min-height:0;overflow:auto}" +
    ".pano.dock .ph{cursor:default}.pano.dock .dv-default-tab-action{display:none}" +
    // Renkler panelin tema değişkenlerinden: Tema düğmesi ve VS Code teması bölme başlıklarına da geçer
    ".pano.dock [class*=dockview-theme-]{--dv-group-view-background-color:var(--yh-bg);--dv-tabs-and-actions-container-background-color:var(--yh-pan);" +
    "--dv-activegroup-visiblepanel-tab-background-color:var(--yh-kart);--dv-activegroup-hiddenpanel-tab-background-color:var(--yh-pan);" +
    "--dv-inactivegroup-visiblepanel-tab-background-color:var(--yh-kart);--dv-inactivegroup-hiddenpanel-tab-background-color:var(--yh-pan);" +
    "--dv-activegroup-visiblepanel-tab-color:var(--yh-yazi);--dv-activegroup-hiddenpanel-tab-color:var(--yh-yazi);" +
    "--dv-inactivegroup-visiblepanel-tab-color:var(--yh-yazi);--dv-inactivegroup-hiddenpanel-tab-color:var(--yh-yazi);" +
    "--dv-separator-border:var(--yh-kenar);--dv-tab-divider-color:var(--yh-kenar)}";

  function stil(nonce) {
    if (document.getElementById("yh-dock-stil")) return;
    var s = document.createElement("style");
    s.id = "yh-dock-stil";
    if (nonce) s.setAttribute("nonce", nonce);
    s.textContent = CSS;
    document.head.appendChild(s);
  }
  var NONCE = (typeof document !== "undefined" && document.currentScript && document.currentScript.nonce) || "";

  function kapat() {
    clearTimeout(zaman);
    // Paneller dispose'dan önce #pano'ya döner, yoksa bölmeyle birlikte silinir
    Object.keys(kutular).forEach(function (id) { if (pano) pano.appendChild(kutular[id]); });
    if (api) api.dispose();
    if (pano) {
      Array.prototype.slice.call(pano.children).forEach(function (x) { if (x.getAttribute("data-dock") !== null) pano.removeChild(x); });
      pano.classList.remove("dock");
      pano.style.height = "";
    }
    api = null; pano = null; duzen = null; kutular = {};
  }

  function baslik(id) {
    var t = id;
    (g.PANELLER || []).forEach(function (x) { if (x[0] === id) t = x[1]; });
    return t;
  }

  // Göç (EKO-KPT-2b): dockview öncesi kayıt {sira, boyut, gizli}. Sıra ve genişlik ilk dizilime taşınır;
  // kayıtta olmayan (yeni) panel sona gelir, artık olmayan ya da yinelenen kimlik atlanır.
  function sirala(idler, sira) {
    var l = [];
    (Array.isArray(sira) ? sira : []).concat(idler).forEach(function (id) {
      if (idler.indexOf(id) >= 0 && l.indexOf(id) < 0) l.push(id);
    });
    return l;
  }

  // Panel ekleme: ilk açılışta kayıtlı ya da PANELLER yüzdeleriyle satırlara dizilir; sonradan açılan panel en alta gelir.
  function ekle(idler) {
    var gen = {}, top = 0, onceki = null;
    (g.PANELLER || []).forEach(function (x) { gen[x[0]] = x[2]; });
    idler.forEach(function (id) {
      var w = Number((((duzen && duzen.boyut) || {})[id] || {}).w || gen[id] || 50), yan = onceki && top + w <= 100.5;
      var s = { id: id, component: id, title: baslik(id) };
      if (api.panels.length) s.position = yan ? { referencePanel: onceki, direction: "right" } : { direction: "below" };
      api.addPanel(s);
      top = yan ? top + w : w; onceki = id;
    });
  }

  function kaydet(yaz) {
    clearTimeout(zaman);
    zaman = setTimeout(function () { if (api && duzen) { duzen.dock = api.toJSON(); duzen.dockSurum = SURUM; yaz(); } }, 300);
  }

  function kur(p, d, yaz, kit) {
    pano = p; duzen = d;
    var bolumler = {};
    Array.prototype.slice.call(p.children).forEach(function (x) {
      if (x.classList.contains("panel")) bolumler[x.getAttribute("data-panel")] = x;
    });
    stil(NONCE);
    p.classList.add("dock");
    p.style.height = Math.max(1100, (g.innerHeight || 800) - 120) + "px"; // üç satır: canlı bant, kartlar, yol haritası
    var kap = document.createElement("div");
    kap.setAttribute("data-dock", "");
    kap.style.height = "100%";
    p.appendChild(kap);
    api = kit.createDockview(kap, {
      theme: kit.themeLight,
      defaultRenderer: "always", // arkadaki sekme de belgede kalır
      disableFloatingGroups: true,
      createComponent: function (o) {
        var el = document.createElement("div");
        el.className = "dv-yh";
        var b = bolumler[o.name];
        if (b) {
          kutular[o.name] = b;
          b.hidden = false;
          var h = b.querySelector(".ph");
          if (h) { h.removeAttribute("draggable"); h.removeAttribute("title"); } // taşıma sekmeden yapılır
          el.appendChild(b);
        }
        return { element: el, init: function () {} };
      }
    });
    var gorunen = Object.keys(bolumler).filter(function (id) { return !d.gizli[id]; });
    Object.keys(bolumler).forEach(function (id) { bolumler[id].hidden = !!d.gizli[id]; });
    var kayitli = !!d.dock && d.dockSurum === SURUM;
    if (kayitli) {
      try { api.fromJSON(d.dock); } catch (x) {
        kayitli = false; // bozuk / uyumsuz kayıt: sira / boyut dizilimi
        // yarıda kalan yüklemenin aldığı paneller #pano'ya döner, yoksa yeniden eklenmez
        Object.keys(kutular).forEach(function (id) { p.appendChild(kutular[id]); });
        kutular = {};
        api.clear();
      }
    }
    esitle(gorunen, bolumler);
    if (!kayitli) { boyutBekle = true; satirBoyut(); }
    api.onDidLayoutChange(function () { kaydet(yaz); });
  }

  // İlk dizilimde satır yükseklikleri: canlı bant ve kartlar içeriği kadar, kalan yer yol haritasına.
  // Sekme gizliyken bölmenin boyu 0'dır: yükseklik sekme görününce (YhDock.goruldu) verilir.
  function satirBoyut() {
    if (!api || !boyutBekle || !pano || !pano.clientHeight) return;
    boyutBekle = false;
    [["canli", 210], ["beklenen", 360]].forEach(function (x) {
      var pn = api.getPanel(x[0]);
      try { if (pn && pn.group) pn.group.api.setSize({ height: x[1] }); } catch (e) { /* eski dockview: eşit satır kalır */ }
    });
  }

  // Görünürlük: gizlenen panel bölmeden çıkar ve #pano'da saklanır, açılan panel bölme olur.
  function esitle(gorunen, bolumler) {
    api.panels.slice().forEach(function (x) {
      if (gorunen.indexOf(x.id) >= 0 && kutular[x.id]) return;
      var b = kutular[x.id];
      if (b) { b.hidden = true; pano.appendChild(b); delete kutular[x.id]; }
      api.removePanel(x);
    });
    var eksik = sirala(gorunen, duzen && duzen.sira).filter(function (id) { return !kutular[id]; });
    eksik.forEach(function (id) { bolumler[id].hidden = false; });
    ekle(eksik);
  }

  g.YhDock = {
    /** Pano sekmesi görününce çağrılır: bekleyen satır yükseklikleri uygulanır. */
    goruldu: function () { satirBoyut(); },
    /** @returns {boolean} true: yerleşimi dockview yönetiyor */
    uygula: function (p, d, yaz) {
      var kit = g["dockview-core"];
      if (!kit || (g.innerWidth && g.innerWidth < 900)) { if (api) kapat(); return false; }
      // Yeni çizim yeni #pano getirir; "Düzeni sıfırla" ve eklentiden gelen kayıt yeni düzen nesnesi getirir
      if (api && (p !== pano || d !== duzen)) kapat();
      try {
        if (!api) { kur(p, d, yaz, kit); return true; }
        var bolumler = {};
        Array.prototype.slice.call(p.children).forEach(function (x) {
          if (x.classList.contains("panel")) bolumler[x.getAttribute("data-panel")] = x;
        });
        Object.keys(kutular).forEach(function (id) { bolumler[id] = kutular[id]; });
        esitle(Object.keys(bolumler).filter(function (id) { return !d.gizli[id]; }), bolumler);
        return true;
      } catch (x) {
        if (g.console) g.console.error("yh dock", x);
        kapat();
        return false;
      }
    }
  };
})(typeof window !== "undefined" ? window : globalThis);
