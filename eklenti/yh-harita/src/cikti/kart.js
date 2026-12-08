// Çıktı kartı (EKO-KPT-6a): `yh eko veri cikti` bölümünden HTML ve düğme listesi. Saf modül: vscode'suz sınanır.
"use strict";
const path = require("path");

// Uzantıya göre açma düğmesi. Listede olmayan tür (exe, bat, ps1 …) hiç açılmaz: yalnız konum ve yol.
const ACMA = [
  { is: "stl", ad: "STL aç", uzanti: ["stl"] },
  { is: "blender", ad: "Blender aç", uzanti: ["blend"] },
  { is: "rapor", ad: "Rapor aç", uzanti: ["md", "txt", "log", "json", "jsonl", "csv", "html", "htm", "pdf", "png", "jpg", "jpeg"] },
];
const DISARIDA = ["stl", "blend", "html", "htm", "pdf"]; // işletim sisteminin uygulamasıyla açılanlar

const uzanti = (yol) => {
  const m = /\.([^.\\/]+)$/.exec(String(yol || ""));
  return m ? m[1].toLowerCase() : "";
};

const esc = (t) => String(t == null ? "" : t)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const acmaTurleri = (yol) => ACMA.filter((a) => a.uzanti.includes(uzanti(yol)));

/**
 * Kişinin elle yapacağı iş için terminal komutu (EKO-KPT-6b); yalnız panoya gider, eklenti çalıştırmaz.
 * Açılabilir tür dosyayı açar; ötekiler (exe, ps1 …) yalnız klasöre gider, komut dosyayı çalıştırmasın.
 */
function komut(yol, platform = process.platform) {
  const win = platform === "win32", ac = acmaTurleri(yol).length > 0;
  const hedef = ac ? String(yol) : path[win ? "win32" : "posix"].dirname(String(yol));
  // PowerShell eğik tek tırnakları da tırnak sayar; hepsi ikilenir.
  const tirnakli = "'" + (win ? hedef.replace(/['‘’‚‛]/g, "$&$&") : hedef.replace(/'/g, "'\\''")) + "'";
  if (win) return (ac ? "Invoke-Item" : "Set-Location") + " -LiteralPath " + tirnakli;
  return (ac ? (platform === "darwin" ? "open " : "xdg-open ") : "cd ") + tirnakli;
}

/** Kartın düğmeleri: dosya, klasör, komut; ajan ve makine adı biliniyorsa. Dosya yoksa yalnız kopyalananlar. */
function dugmeler(d, makine) {
  const kopyala = { is: "kopyala", ad: "Yolu kopyala" };
  const kimde = [].concat(d.ajan ? { is: "ajan", ad: "Ajan: " + d.ajan } : [], makine ? { is: "makine", ad: "Makine: " + makine } : []);
  if (d.var === false) return [kopyala, ...kimde];
  return acmaTurleri(d.tam).map((a) => ({ is: a.is, ad: a.ad }))
    .concat({ is: "konum", ad: "Konum" }, { is: "klasor", ad: "Klasörü aç" }, kopyala,
      { is: "komut", ad: "Komutu kopyala" }, kimde);
}

const boyMetni = (b) => b >= 1048576 ? (b / 1048576).toFixed(1) + " MB" : Math.ceil((b || 0) / 1024) + " KB";

function kart(d, makine) {
  const ust = [d.ajan, d.proje, String(d.degisim || "").slice(0, 16).replace("T", " "), boyMetni(d.boy)].filter(Boolean);
  const ad = String(d.ad || "");
  return '<div class="kart" title="' + esc(d.tam) + '"><div class="ad">' + esc(ad.split("/").pop()) + "</div>"
    + '<div class="alt">' + esc(ust.join(" · ")) + "</div>"
    + '<div class="alt">' + esc(ad) + (d.var === false ? " · dosya yok" : "") + "</div>"
    + '<div class="dugmeler">'
    + dugmeler(d, makine).map((b) => '<button data-is="' + b.is + '" data-yol="' + esc(d.tam) + '">' + esc(b.ad) + "</button>").join("")
    + "</div></div>";
}

const KATALOG = {
  yok: "Katalog dosyası bulunamadı.",
  "okunamadı": "Katalog okunamadı.",
  ayarsiz: 'Katalog ayarlı değil: .yolharitasi.toml içine [baglayicilar] katalog = "…/katalog.db" yazılır.',
};

/** Gövde HTML'i. veri: `cikti` bölümü; null ise okunamadı. */
function govde(veri, makine) {
  const ust = '<button data-is="yenile">Yenile</button>';
  if (!veri || !Array.isArray(veri.liste)) return ust + "<p>Çıktılar okunamadı.</p>";
  const bolum = (baslik, kaynak, bos) => {
    const l = veri.liste.filter((d) => d.kaynak === kaynak);
    return "<h3>" + baslik + " (" + l.length + ")</h3>" + (l.length ? l.map((d) => kart(d, makine)).join("") : "<p>" + bos + "</p>");
  };
  return ust
    + bolum("Ajan çıktıları", "katalog", esc(KATALOG[veri.katalog || "ayarsiz"] || "Ajan çıktısı yok."))
    + bolum("Koşu kayıtları", "kosu", "Koşu kaydı yok.");
}

const STIL = "body{font-family:var(--vscode-font-family,sans-serif);color:var(--vscode-foreground,#ccc);padding:0 8px}"
  + "h3{font-size:12px;text-transform:uppercase;opacity:.8}"
  + ".kart{border:1px solid var(--vscode-panel-border,#444);border-radius:4px;padding:6px 8px;margin:0 0 6px}"
  + ".ad{font-weight:600;overflow-wrap:anywhere}.alt{font-size:11px;opacity:.75;overflow-wrap:anywhere}"
  + ".dugmeler{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}"
  + "button{background:var(--vscode-button-background,#0e639c);color:var(--vscode-button-foreground,#fff);"
  + "border:0;border-radius:2px;padding:2px 8px;cursor:pointer}";

/** Sayfa bir kez yüklenir; sonraki çizimler postMessage ile gövdeye gider (tık ve kaydırma kaybolmaz). */
function sayfa(nonce) {
  return '<!doctype html><html lang="tr"><head><meta charset="utf-8">'
    + '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'nonce-' + nonce
    + "'; style-src 'nonce-" + nonce + "'\">"
    + '<style nonce="' + nonce + '">' + STIL + '</style></head><body><div id="govde"><p>Yükleniyor…</p></div>'
    + '<script nonce="' + nonce + '">'
    + "const v = acquireVsCodeApi(), g = document.getElementById('govde'); let son = '';"
    + "window.addEventListener('message', (e) => { if (e.data.govde !== son) { son = e.data.govde; g.innerHTML = son; } });"
    + "document.addEventListener('click', (e) => { const b = e.target.closest('button'); "
    + "if (b) v.postMessage({ is: b.dataset.is, yol: b.dataset.yol }); });"
    + "v.postMessage({ is: 'yenile' });"
    + "</script></body></html>";
}

module.exports = { dugmeler, govde, komut, sayfa, uzanti, DISARIDA };
