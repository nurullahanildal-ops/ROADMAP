// Dosya Merkezi TreeView'u (EKO-KPT-5a): proje seçici, ağaç, arama, tür filtresi, büyük / son değişen, breadcrumb.
// Eylemler (EKO-KPT-5b): aç, konumu göster, yolu kopyala.
// Bağlama: kaydet(context, vscode, projeler); projeler() → [{ad, kok}] ya da onu veren söz. Görünüm kimliği GORUNUM.
"use strict";
const agac = require("./agac");

const GORUNUM = "yh.dosyalar";
const SIRA_ADI = { agac: "Ağaç", buyuk: "En büyük dosyalar", yeni: "Son değişen dosyalar" };

function kaydet(context, vscode, projeler) {
  const durum = { proje: null, ara: "", tur: "", sira: "agac" };
  const degisti = new vscode.EventEmitter();
  let gorunum = null, secili = "";

  const kokListesi = async () => agac.kokler(await projeler());
  const duz = () => durum.sira !== "agac" || !!durum.ara || !!durum.tur; // süzme açıkken ağaç değil düz liste

  const ciz = () => {
    if (gorunum) {
      const p = durum.proje;
      const parca = p ? [agac.kirinti(p.ad, secili)] : [];
      if (durum.sira !== "agac") parca.push(SIRA_ADI[durum.sira]);
      if (durum.ara) parca.push("arama: " + durum.ara);
      if (durum.tur) parca.push("tür: " + durum.tur);
      gorunum.message = p ? parca.join(" · ") : "Proje bulunamadı.";
    }
    degisti.fire(undefined);
  };

  const saglayici = {
    onDidChangeTreeData: degisti.event,
    async getChildren(oge) {
      if (!durum.proje) {
        durum.proje = (await kokListesi())[0] || null;
        if (durum.proje) ciz();
      }
      if (!durum.proje) return [];
      const kok = durum.proje.kok;
      if (oge) return oge.dosyalar || (oge.klasor ? agac.listele(kok, oge.yol) : []);
      // Öteki makine (EKO-KPT-13): ağaçta makine başına bir grup; arama / tür süzmesinde listenin sonunda.
      if (durum.sira !== "agac") return agac.sec(agac.tara(kok).dosyalar, durum); // uzak dosyanın boyu / zamanı yok
      const uzak = agac.uzakDosyalar(kok);
      if (duz()) return agac.sec(agac.tara(kok).dosyalar, durum).concat(agac.sec(uzak, durum));
      const gruplar = [...new Set(uzak.map((d) => d.makine))].map((m) => ({
        ad: "Öteki makine: " + m, yol: "", tam: "yh-uzak:" + m, klasor: true, dosyalar: uzak.filter((d) => d.makine === m),
      }));
      return agac.listele(kok, "").concat(gruplar);
    },
    getTreeItem(d) {
      if (d.makine || d.dosyalar) {
        const u = new vscode.TreeItem(d.ad, d.klasor ? vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
        u.id = d.tam;
        u.tooltip = d.klasor ? "Ana dala henüz girmemiş dosyalar" : d.makine + " · " + d.tam;
        u.contextValue = d.klasor ? "yhUzakGrup" : "yhUzakDosya";
        if (!d.klasor) {
          u.description = d.makine + " · " + d.yol;
          u.command = { command: "yh.dosya.ac", title: "Aç", arguments: [d] };
        }
        return u;
      }
      const t = new vscode.TreeItem(d.ad, d.klasor ? vscode.TreeItemCollapsibleState.Collapsed : vscode.TreeItemCollapsibleState.None);
      t.id = d.tam;
      t.tooltip = d.tam;
      t.resourceUri = vscode.Uri.file(d.tam);
      t.contextValue = d.klasor ? "yhKlasor" : "yhDosya";
      if (!d.klasor) t.command = { command: "yh.dosya.ac", title: "Aç", arguments: [d] }; // tek tıkla aç
      if (duz()) {
        t.description = durum.sira === "buyuk" ? Math.ceil(d.boy / 1024) + " KB"
          : durum.sira === "yeni" ? new Date(d.zaman).toLocaleString("tr-TR") : d.yol;
      }
      return t;
    },
  };

  const sor = async (secenekler, baslik) => vscode.window.showQuickPick(secenekler, { title: baslik, matchOnDescription: true });

  // Eylemler (EKO-KPT-5b): sağ tıklanan ya da seçili öğe; yol her seferinde seçili projenin köküne karşı yeniden çözülür.
  const eylem = (is) => async (oge) => {
    const d = oge || (gorunum.selection && gorunum.selection[0]);
    if (!d || d.dosyalar) return;
    if (d.makine) { await is(null, d); return; }
    const tam = durum.proje && agac.coz(durum.proje.kok, d.tam);
    if (!tam) { await vscode.window.showWarningMessage("Dosya bulunamadı ya da proje dışında: " + d.tam); return; }
    await is(tam, d);
  };

  const komutlar = {
    "yh.dosya.ac": eylem(async (tam, d) => {
      if (d.klasor) return;
      const y = d.makine ? durum.proje && agac.uzakKopya(durum.proje.kok, d) : tam;
      if (!y) { await vscode.window.showWarningMessage("Uzak dosya okunamadı: " + d.makine + " · " + d.yol); return; }
      await vscode.commands.executeCommand("vscode.open", vscode.Uri.file(y));
    }),
    "yh.dosya.konum": eylem((tam, d) => d.makine
      ? vscode.window.showWarningMessage("Dosya " + d.makine + " makinesinde; bu diskte konumu yok.")
      : vscode.commands.executeCommand("revealFileInOS", vscode.Uri.file(tam))),
    "yh.dosya.kopyala": eylem((tam, d) => vscode.env.clipboard.writeText(d.makine ? d.tam : tam)),
    "yh.dosya.proje": async () => {
      const s = await sor((await kokListesi()).map((p) => ({ label: p.ad, description: p.kok, proje: p })), "Proje seç");
      if (!s) return;
      durum.proje = s.proje; durum.ara = ""; durum.tur = ""; secili = "";
      ciz();
    },
    "yh.dosya.ara": async () => {
      const q = await vscode.window.showInputBox({ title: "Dosya ara (boş: aramayı kaldır)", value: durum.ara });
      if (q === undefined) return;
      durum.ara = q.trim();
      ciz();
    },
    "yh.dosya.tur": async () => {
      if (!durum.proje) return;
      const l = agac.turler(agac.tara(durum.proje.kok).dosyalar).map((t) => ({ label: t.tur, description: t.adet + " dosya", tur: t.tur }));
      const s = await sor([{ label: "Bütün türler", tur: "" }].concat(l), "Tür filtresi");
      if (!s) return;
      durum.tur = s.tur;
      ciz();
    },
    "yh.dosya.gorunum": async () => {
      const s = await sor(Object.keys(SIRA_ADI).map((k) => ({ label: SIRA_ADI[k], sira: k })), "Görünüm");
      if (!s) return;
      durum.sira = s.sira;
      ciz();
    },
    "yh.dosya.yenile": () => ciz(),
  };

  const projeSec = (hedef) => {
    const gec = agac.kokler([hedef])[0];
    if (!gec) return false;
    durum.proje = gec; durum.ara = ""; durum.tur = ""; secili = "";
    ciz();
    return true;
  };

  gorunum = vscode.window.createTreeView(GORUNUM, { treeDataProvider: saglayici, showCollapseAll: true });
  gorunum.onDidChangeSelection((e) => {
    const d = e.selection && e.selection[0];
    if (d) { secili = d.yol; gorunum.message = agac.kirinti(durum.proje.ad, secili) + " · " + d.tam; }
  });
  context.subscriptions.push(gorunum, degisti,
    ...Object.keys(komutlar).map((k) => vscode.commands.registerCommand(k, komutlar[k])));
  return { saglayici, durum, komutlar: Object.keys(komutlar), projeSec };
}

module.exports = { kaydet, GORUNUM };
