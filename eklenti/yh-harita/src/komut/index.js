// yh komutlarının argüman kurucuları (EKO-CKR-4a: extension.js'ten ayrıldı); saf işlevler, vscode gerekmez.
"use strict";
const fs = require("fs");
const path = require("path");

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
  if (c.tur === "toplama") { // Toplama paneli (MOT-BAS-35a): kalem kararı yalnız kaydedilir, uygulamaz
    if (!/^[A-Za-z0-9._-]{1,64}$/.test(String(c.kod))) return null;
    return [...taban, "toplama", ret ? "ret" : "onay", c.kod, "--soz", soz];
  }
  return null;
}

// Canlı bantta Durdur (MOT-HRT-31b): `yh kos dur --kisi`; eldeki madde bitince durur, gece kipi de durur.
function durKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "dur", "--kisi"];
}

// Yenile (MOT-HRT-38): `yh uret`; harita.json yeniden yazılır, panel son hâli çizer.
function yenileUretKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "uret"];
}

// Otomatik yenile: yol-haritasi/ altında bir not değişince (Obsidian, editör, ajan) kısa bekleyip `yh uret` çalışır;
// harita.json yazılınca panel, kenar kokpit ve durum çubuğu kendiliğinden yenilenir. _durum/ izlenmez; uret'in kendi
// yazdığı notlar (SIMDI.md, Roadmap.md …) çalışırken ve hemen sonrasındaki soğumada yok sayılır: döngü kurulmaz.
function otoYenileci(uret, bekleMs, sogumaMs, saat) {
  bekleMs = bekleMs == null ? 1500 : bekleMs;
  sogumaMs = sogumaMs == null ? 3000 : sogumaMs;
  saat = saat || Date.now;
  let zaman = null, calisiyor = false, sus = 0;
  return function tetikle(yol) {
    if (/[\\/]_durum[\\/]/.test(String(yol || ""))) return false;
    if (calisiyor || saat() < sus) return false;
    if (zaman) clearTimeout(zaman);
    zaman = setTimeout(() => {
      zaman = null; calisiyor = true;
      uret(() => { calisiyor = false; sus = saat() + sogumaMs; });
    }, bekleMs);
    return true;
  };
}

// Koşu sonu dört düğme (MOT-HRT-34b, F-0026): commit | birlestir | push | depo. Ad ve aşama beyaz listeden geçer;
// kokpitten gelen başka hiçbir alan komuta girmez. Öneri salt okur; uygula yalnız kişi onay penceresinde "Onayla" derse.
const KOS_ISLEM = {
  commit: { etiket: "Commit et", soru: "Değişiklikler madde başına commit'lensin mi?", oneri: true },
  birlestir: { etiket: "Ana dala birleştir", soru: "Gece dalı ana dala birleştirilsin mi?", oneri: true },
  push: { etiket: "Push et", soru: "Ana dal uzak depoya gönderilsin mi? (zorla gönderme yok)", oneri: true },
  depo: { etiket: "Özel depo aç", soru: "GitHub'da gizli depo açılıp uzak bağlantı kurulsun mu?", oneri: false },
};

function kosIslemKomutu(kok, ad, asama) {
  const i = Object.prototype.hasOwnProperty.call(KOS_ISLEM, String(ad)) ? KOS_ISLEM[ad] : null;
  if (!i || !kok || (asama !== "oneri" && asama !== "uygula")) return null;
  const taban = ["-3.12", "-m", "yolharitasi", "--kok", kok];
  if (ad === "depo") return asama === "uygula" ? [...taban, "depo", "ac"] : null;
  return [...taban, ad, asama];
}

// Onay penceresi metni: başlık soru, ayrıntı önerinin çıktısı (uzunsa kırpılır).
function kosIslemOnay(ad, oneriCikti) {
  const i = KOS_ISLEM[ad];
  const ayr = String(oneriCikti || "").trim();
  return { metin: i.soru, ayrinti: ayr.length > 1500 ? ayr.slice(0, 1500) + "\n…" : ayr, dugme: i.etiket };
}

// Duraklat ve Devam et (MOT-HRT-37d): `yh duraklat KOD` / `yh devam KOD`; kod doğrulanır.
function duraklatKomutu(kok, c, devam) {
  const kod = String((c && c.kod) || "");
  if (!/^[A-Za-z0-9._-]+$/.test(kod)) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, devam ? "devam" : "duraklat", kod];
}

// Canlı bantta Vekili aç: `yh vekil ac` (kişi düzeyi `~/.yolharitasi/kisi.toml` `[vekil] acik = true`).
function vekilKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "vekil", "ac"];
}
// Bu makinede kişi vekili açık mı (motorun ayar.kisi_vekil'i gibi; `YH_EV` testlerde ev dizininin yerine geçer).
// true / false; dosya okunamazsa null (bant düğme göstermez).
function kisiVekil(ev) {
  const dizin = ev || process.env.YH_EV || path.join(require("os").homedir(), ".yolharitasi");
  let metin = "";
  try { metin = fs.readFileSync(path.join(dizin, "kisi.toml"), "utf8"); } catch (e) { return e && e.code === "ENOENT" ? false : null; }
  let bolum = "";
  for (const s of metin.replace(/^﻿/, "").split(/\r?\n/)) {
    const t = s.replace(/#.*$/, "").trim();
    const b = /^\[([^\]]+)\]$/.exec(t);
    if (b) { bolum = b[1].trim(); continue; }
    const d = /^acik\s*=\s*(true|false)$/.exec(t);
    if (bolum === "vekil" && d) return d[1] === "true";
  }
  return false;
}

// Claude'a sor (MOT-KOS-37e): düğme `yh iste <tür> <hedef>` çağırır; tür ve hedef doğrulanır.
function isteKomutu(kok, c) {
  if (!c || !["sorun", "soru", "hata"].includes(c.tur)) return null;
  const hedef = String(c.hedef || "").trim();
  if (!hedef || hedef.startsWith("-")) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "iste", c.tur, hedef];
}

// Ajan başlat: terminal yok, `/yh-kos` gibi. Düğme `yh ikinci KOD --kos --json` çağırır: motor denetler (red / uyarı),
// maddeyi sıranın en önüne alır ve sürücü yoksa `kos devret --kip gece` ile koşuyu başlatır; sürüyorsa ilk boş yuvada alınır.
// Uyarı varsa yalnız kişi onay kutusunu işaretlediyse `--onay` eklenir.
const IKINCI_KOD = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
function ikinciKomutu(kok, c) {
  if (!c || !IKINCI_KOD.test(String(c.kod || ""))) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "ikinci", String(c.kod), "--kos", ...(c.onay ? ["--onay"] : []), "--json"];
}
function ikinciKarar(c, cikti) {
  let r = null;
  try { r = JSON.parse(String(cikti || "").trim().split(/\r?\n/).pop()); } catch (e) { r = null; }
  if (!r || !Array.isArray(r.red) || !Array.isArray(r.uyari)) return { ok: false, red: ["denetim okunamadı"], uyari: [] };
  if (r.red.length) return { ok: false, red: r.red, uyari: r.uyari };
  if (r.cikis === 2 || (r.uyari.length && !(c && c.onay))) return { ok: false, red: [], uyari: r.uyari, onayGerek: true };
  if (r.cikis !== 0) return { ok: false, red: [String(r.metin || "başlatılamadı")], uyari: r.uyari };
  return { ok: true, red: [], uyari: r.uyari, metin: String(r.metin || "Koşu başladı"), surucu: String(r.surucu || "") };
}

// VS Code'da aç (madde): `yh plan KOD` maddenin plan notunu bulur, yoksa açar (planlar/KOD-….md); çıktı "var: yol" / "açıldı: yol".
function planKomutu(kok, kod) {
  if (!IKINCI_KOD.test(String(kod || ""))) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "plan", String(kod)];
}
function planYolu(cikti) {
  const m = /^(?:var|açıldı): (.+)$/m.exec(String(cikti || ""));
  return m ? { yol: m[1].trim(), yeni: m[0].startsWith("açıldı") } : null;
}

// Canlı bantta Laptopta başlat: ekip kipinde `yh kos uzak --makine AD --json` (K-0323); hedef makineye koşu isteği gönderir.
function uzakKomutu(kok, c) {
  const mk = String((c && c.makine) || "");
  if (mk && !/^[a-z0-9][a-z0-9_-]*$/.test(mk)) return null;
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "uzak", ...(mk ? ["--makine", mk] : []), "--json"];
}

// Canlı bantta Koşuyu başlat: `/yh-kos` ile aynı (`yh kos devret --kip gece`); sürücü varsa "ZATEN SÜRÜYOR" döner.
// Gece kipi: kişi bir sohbete yazınca koşu durmaz; yalnız Durdur (`kos dur --kisi`) durdurur (2026-12-08: kos kipi
// açılan sürücüler her istemde duruyordu, 29 duruşun 22'si buydu).
function kosBaslatKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "kos", "devret", "--kip", "gece"];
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

// Hesap seçici (MOT-HRT-36c): dizin adı -> etiket (motorun kos._etiket'iyle aynı; kişi adı etikete girmez).
function hesapEtiketi(dizin) {
  const ad = path.basename(String(dizin || "").replace(/[\/]+$/, ""));
  return ad.indexOf("-") >= 0 ? ".claude-" + ad.slice(ad.lastIndexOf("-") + 1) : ad || ".claude";
}

// Hesap dizinleri: ayar (yh.hesaplar) doluysa o; yoksa ev dizinindeki .claude ve .claude-* (içinde .credentials.json olanlar).
function hesapListe(ev, ek) {
  let adaylar = Array.isArray(ek) ? ek.map(String).filter(Boolean) : [];
  if (!adaylar.length) {
    try {
      adaylar = fs.readdirSync(ev).filter((a) => a === ".claude" || a.startsWith(".claude-")).map((a) => path.join(ev, a));
    } catch (e) { adaylar = []; }
  }
  return adaylar.filter((d) => { try { return fs.statSync(path.join(d, ".credentials.json")).isFile(); } catch (e) { return false; } })
    .map((d) => ({ etiket: hesapEtiketi(d), dizin: d }));
}

// Hesap geçişi: kod ve hesap etiketi doğrulanır; ana hesap (.claude) için CLAUDE_CONFIG_DIR ayarlanmaz (boş = varsayılan).
// Dönüş: { ara: yh argümanları, env, metin } ya da null. Kişi Enter'a basar (calistir: false).
function hesapKomutu(kok, c, liste, ev) {
  if (!c || !/^[A-Za-z0-9._-]+$/.test(String(c.kod || ""))) return null;
  const h = (liste || []).find((x) => x.etiket === c.ad);
  if (!h) return null;
  const varsayilan = path.resolve(h.dizin) === path.resolve(path.join(ev || "", ".claude"));
  return {
    ara: ["-3.12", "-m", "yolharitasi", "--kok", kok, "ara", c.kod, "hesap geçişi: " + h.etiket + " hesabına geçildi", "--sirada", "/yh " + c.kod + " ile sür"],
    env: varsayilan ? { CLAUDE_CONFIG_DIR: null } : { CLAUDE_CONFIG_DIR: h.dizin },
    metin: 'claude "/yh ' + c.kod + '"',
  };
}

function bugunTarih(d) {
  const p = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
}

module.exports = { cevapKomutu, durKomutu, yenileUretKomutu, otoYenileci, KOS_ISLEM, kosIslemKomutu, kosIslemOnay, duraklatKomutu, vekilKomutu, kisiVekil, isteKomutu, IKINCI_KOD, ikinciKomutu, ikinciKarar, planKomutu, planYolu, uzakKomutu, kosBaslatKomutu, eylemKomutu, hesapEtiketi, hesapListe, hesapKomutu, bugunTarih };
