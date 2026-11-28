// VS Code paneli: 'yh: Haritayı aç' (MOT-HRT-3a). harita.json ve kos_canli.json izlenir; değişince panel yenilenir.
// vscode parametre olarak verilebilir (sahte vscode ile node sınaması); yoksa gerçeği yüklenir.
"use strict";
const fs = require("fs");
const path = require("path");

const DURUM = ["yol-haritasi", "_durum"];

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

function canliKod(kok, simdi) { // simdi: saniye (epoch); 10 dk güncellenmeyen kayıt bayat

  const c = jsonOku(path.join(kok, ...DURUM, "kos_canli.json"));
  if (!c || !c.madde) return "";
  const t = Number(c.guncelleme);
  if (t && simdi - t > 600) return "";
  return c.madde.kod || "";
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
  return null;
}

// Claude'a sor (MOT-KOS-37e): düğme `yh iste <tür> <hedef>` çağırır; tür ve hedef doğrulanır.
function isteKomutu(kok, c) {
  if (!c || !["sorun", "soru", "hata"].includes(c.tur)) return null;
  const hedef = String(c.hedef || "").trim();
  if (!hedef || hedef.startsWith("-")) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "iste", c.tur, hedef];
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

function bugunTarih(d) {
  const p = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
}

function yhCalistir(kok, args, cb) {
  const env = Object.assign({}, process.env, { PYTHONPATH: MOTOR, PYTHONIOENCODING: "utf-8" });
  require("child_process").execFile("py", args, { cwd: kok, env, encoding: "utf8", timeout: 60000 }, (err, out, errout) => cb(err, out, errout));
}

function nonceUret() {
  return require("crypto").randomBytes(16).toString("base64");
}

// CSP (MOT-HRT-11): hiçbir şey varsayılan açık değil; betik yalnız nonce; stil <style nonce> ve cspSource;
// satır içi style="" yalnız veriden gelen genişlik/renk için (style-src-attr); görsel/yazı tipi cspSource.
function csp(nonce, cspSource) {
  const k = cspSource || "";
  return ["default-src 'none'",
    "script-src 'nonce-" + nonce + "'",
    "style-src " + k + " 'nonce-" + nonce + "'",
    "style-src-attr 'unsafe-inline'",
    "img-src " + k + " data:",
    "font-src " + k].join("; ");
}

// ayar: {nonce, cspSource, kokpitUri}; yoksa (sınama / eski çağrı) betik gömülür, CSP yazılmaz.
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
  const gomulu = '<script id="veri" type="application/json">' + j + "</script>\n" + betik;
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
function kacis(t) {
  return String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function kenarSayfa(veri, ayar) {
  const p = (veri && veri.pano) || {};
  const y = Number(p.bitis && p.bitis.yuzde != null ? p.bitis.yuzde : 0) || 0;
  const simdi = p.simdi || {};
  const sade = simdi.sade || simdi.baslik || "";
  const bekle = (p.kisiden && p.kisiden.sayi) || 0;
  const sira = (p.siradaki || []).slice(0, 3);
  const nonce = (ayar && ayar.nonce) || "";
  const n = nonce ? ' nonce="' + nonce + '"' : "";
  const kuralCsp = nonce ? '<meta http-equiv="Content-Security-Policy" content="' + csp(nonce, ayar.cspSource) + '">' : "";
  const li = sira.map((m) => "<li><b>" + kacis(m.kod) + "</b> " + kacis(m.sade || m.baslik) + "</li>").join("") || "<li>Sırada iş yok</li>";
  return '<!doctype html><html lang="tr"><head><meta charset="utf-8">' + kuralCsp + "<style" + n + ">" +
    "body{font-family:var(--vscode-font-family);color:var(--vscode-foreground);background:var(--vscode-sideBar-background);padding:8px;font-size:var(--vscode-font-size)}" +
    ".cubuk{height:8px;background:var(--vscode-progressBar-background);border-radius:4px;opacity:.9}" +
    ".iz{height:8px;background:var(--vscode-input-background);border-radius:4px;margin-top:4px}" +
    "h4{margin:12px 0 4px;color:var(--vscode-descriptionForeground);font-weight:600}ul{padding-left:16px;margin:0}li{margin:2px 0}" +
    "button{width:100%;margin-top:12px;padding:6px;border:0;cursor:pointer;color:var(--vscode-button-foreground);background:var(--vscode-button-background)}" +
    "button:hover{background:var(--vscode-button-hoverBackground)}" +
    "</style></head><body>" +
    "<div><b>%" + y + '</b> tamam</div><div class="iz"><div class="cubuk" style="width:' + y + '%"></div></div>' +
    "<h4>Şu anki iş</h4><div>" + (kacis(sade) || "Şu an iş yok") + "</div>" +
    "<h4>Senden beklenen</h4><div>" + (bekle ? bekle + " iş seni bekliyor" : "Seni bekleyen yok") + "</div>" +
    "<h4>Sıradaki 3 iş</h4><ul>" + li + "</ul>" +
    '<button id="ac">Haritayı aç</button>' +
    "<script" + n + ">const v=acquireVsCodeApi();document.getElementById('ac').addEventListener('click',()=>v.postMessage({komut:'ac'}));</script>" +
    "</body></html>";
}

function activate(context, vscode, calistir) {
  calistir = calistir || yhCalistir;
  vscode = vscode || require("vscode");
  let panel = null;
  let sonbak = null;
  const durum = context.workspaceState || null;
  const kok = () => {
    const f = vscode.workspace.workspaceFolders;
    return f && f.length ? f[0].uri.fsPath : "";
  };
  const gonder = () => {
    if (!panel) return;
    const k = kok();
    panel.webview.postMessage({
      veri: jsonOku(path.join(k, ...DURUM, "harita.json")) || {},
      canli: canliKod(k, Date.now() / 1000),
      sonbak: sonbak,
    });
  };
  let koşuBasi = null;
  if (vscode.window.createStatusBarItem) {
    const sb = vscode.window.createStatusBarItem(vscode.StatusBarAlignment ? vscode.StatusBarAlignment.Left : 1, 0);
    sb.command = "yh.haritayiAc";
    sb.tooltip = "yh: Haritayı aç";
    const yenile = () => {
      const k = kok();
      if (!k) { sb.hide(); return; }
      const veri = jsonOku(path.join(k, ...DURUM, "harita.json"));
      const canli = canliKod(k, Date.now() / 1000);
      sb.text = durumMetni(veri, canli);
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
  }
  const ac = () => {
    const k = kok();
    if (!k) { vscode.window.showWarningMessage("yh: açık klasör yok"); return; }
    if (panel) { panel.reveal(); gonder(); return; }
    const secenek = { enableScripts: true };
    if (vscode.Uri && vscode.Uri.file) secenek.localResourceRoots = [vscode.Uri.file(KAYNAK)];
    panel = vscode.window.createWebviewPanel("yhHarita", "yh Harita", vscode.ViewColumn.Beside, secenek);
    const simdiki = jsonOku(path.join(k, ...DURUM, "harita.json")) || {};
    sonbak = sonBakisFark(simdiki, durum ? durum.get("yh.sonBakis") : null);
    if (durum) durum.update("yh.sonBakis", anlik(simdiki, new Date().toISOString().slice(0, 16).replace("T", " ")));
    const wv = panel.webview;
    const ayar = { nonce: nonceUret(), cspSource: wv.cspSource || "" };
    if (wv.asWebviewUri && vscode.Uri && vscode.Uri.file) ayar.kokpitUri = String(wv.asWebviewUri(vscode.Uri.file(path.join(KAYNAK, "kokpit.js"))));
    wv.html = sayfa(jsonOku(path.join(k, ...DURUM, "harita.json")) || {}, ayar);
    if (panel.webview.onDidReceiveMessage) panel.webview.onDidReceiveMessage((m) => {
      if (m && m.cevap) {
        const args = cevapKomutu(k, m.cevap, bugunTarih(new Date()));
        if (!args) return;
        calistir(k, args, (err, out, errout) => {
          if (err) vscode.window.showWarningMessage("yh: cevap yazılamadı: " + String(errout || err.message).slice(0, 200));
          else { if (vscode.window.showInformationMessage) vscode.window.showInformationMessage("yh: cevap yazıldı: " + m.cevap.kod); gonder(); }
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
      if (m && m.iste) {
        const args = isteKomutu(k, m.iste);
        if (!args) return;
        calistir(k, args, (err, out, errout) => {
          if (err) vscode.window.showWarningMessage("yh: istek yazılamadı: " + String(errout || err.message).slice(0, 200));
          else { if (vscode.window.showInformationMessage) vscode.window.showInformationMessage("yh: " + String(out).trim().slice(0, 120)); gonder(); }
        });
        return;
      }
      const a = m && m.ac;
      if (!a) return;
      const b = bul(k, a.tur, a.ref);
      if (!b) { vscode.window.showWarningMessage("yh: not bulunamadı: " + a.ref); return; }
      vscode.workspace.openTextDocument(vscode.Uri.file(b.yol)).then((doc) =>
        vscode.window.showTextDocument(doc, { selection: new vscode.Range(b.satir, 0, b.satir, 0) }));
    });
    const izleyiciler = ["harita.json", "kos_canli.json"].map((ad) => {
      const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(k, DURUM.join("/") + "/" + ad));
      w.onDidChange(gonder); w.onDidCreate(gonder); w.onDidDelete(gonder);
      return w;
    });
    panel.onDidDispose(() => { izleyiciler.forEach((w) => w.dispose()); panel = null; sonbak = null; });
    gonder();
  };
  if (vscode.window.registerWebviewViewProvider) {
    let gorunum = null;
    const kenarYaz = () => {
      if (!gorunum) return;
      gorunum.webview.html = kenarSayfa(jsonOku(path.join(kok(), ...DURUM, "harita.json")) || {}, { nonce: nonceUret(), cspSource: gorunum.webview.cspSource || "" });
    };
    context.subscriptions.push(vscode.window.registerWebviewViewProvider("yh.kenar", {
      resolveWebviewView(g) {
        gorunum = g;
        g.webview.options = { enableScripts: true };
        if (g.webview.onDidReceiveMessage) g.webview.onDidReceiveMessage((m) => {
          if (m && m.komut === "ac") vscode.commands.executeCommand("yh.haritayiAc");
        });
        if (g.onDidDispose) g.onDidDispose(() => { gorunum = null; });
        kenarYaz();
      },
    }));
    const k0 = kok();
    if (k0 && vscode.workspace.createFileSystemWatcher) {
      const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(k0, DURUM.join("/") + "/harita.json"));
      w.onDidChange(kenarYaz); w.onDidCreate(kenarYaz);
      context.subscriptions.push(w);
    }
  }
  context.subscriptions.push(vscode.commands.registerCommand("yh.haritayiAc", ac));
}

function deactivate() {}

module.exports = { KAYNAK, MOTOR, kenarSayfa, kacis, anlik, sonBakisFark, bildirimMetni, activate, deactivate, sayfa, csp, nonceUret, canliKod, bul, durumMetni, cevapKomutu, isteKomutu, eylemKomutu, bugunTarih };
