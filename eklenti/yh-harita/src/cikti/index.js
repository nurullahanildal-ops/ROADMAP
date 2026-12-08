// Çıktı kartları görünümü (EKO-KPT-6a). Bağlama: kaydet(context, vscode, veri);
// veri() → `yh eko veri cikti --json` bölümünü (okunamazsa null) veren söz. Görünüm kimliği GORUNUM.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const kart = require("./kart");

const GORUNUM = "yh.ciktilar";

function kaydet(context, vscode, veri) {
  let gorunum = null, liste = [];
  const makine = os.hostname(); // listedeki çıktılar bu makinenin diskinde
  const pano = (metin) => vscode.env.clipboard.writeText(metin);

  const ciz = async () => {
    const v = await veri();
    liste = (v && v.liste) || [];
    if (gorunum) await gorunum.webview.postMessage({ govde: kart.govde(v, makine) });
  };

  // Webview'den gelen yol güvenilmez: yalnız son çizilen listedeki kartın o düğmesi çalışır.
  const tik = async (m) => {
    if (!m) return;
    if (m.is === "yenile") { await ciz(); return; }
    const d = liste.find((x) => x.tam === m.yol);
    if (!d || !kart.dugmeler(d, makine).some((b) => b.is === m.is)) return;
    if (m.is === "kopyala") { await pano(d.tam); return; }
    if (m.is === "ajan") { await pano(d.ajan); return; }
    if (m.is === "makine") { await pano(makine); return; }
    if (m.is === "komut") { await pano(kart.komut(d.tam)); return; }
    if (!fs.existsSync(d.tam)) { await vscode.window.showWarningMessage("yh: dosya bulunamadı: " + d.tam); return; }
    const uri = vscode.Uri.file(d.tam);
    if (m.is === "klasor") await vscode.env.openExternal(vscode.Uri.file(path.dirname(d.tam)));
    else if (m.is === "konum") await vscode.commands.executeCommand("revealFileInOS", uri);
    else if (kart.DISARIDA.includes(kart.uzanti(d.tam))) await vscode.env.openExternal(uri);
    else await vscode.commands.executeCommand("vscode.open", uri);
  };

  const saglayici = {
    resolveWebviewView(w) {
      gorunum = w;
      w.webview.options = { enableScripts: true, localResourceRoots: [] };
      w.webview.onDidReceiveMessage(tik);
      if (w.onDidChangeVisibility) w.onDidChangeVisibility(() => { if (w.visible) ciz(); });
      if (w.onDidDispose) w.onDidDispose(() => { gorunum = null; });
      w.webview.html = kart.sayfa(require("crypto").randomBytes(16).toString("base64")); // sayfa açılınca "yenile" ister
    },
  };

  context.subscriptions.push(vscode.window.registerWebviewViewProvider(GORUNUM, saglayici));
  return { saglayici, tik, ciz };
}

module.exports = { kaydet, GORUNUM };
