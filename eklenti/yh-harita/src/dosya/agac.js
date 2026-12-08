// Dosya Merkezi verisi (EKO-KPT-5a): izinli kökler, klasör listesi, tarama, süzme, sıralama, breadcrumb.
// VS Code'a bağlı değil; yalnız okur.
"use strict";
const fs = require("fs");
const path = require("path");

const ATLA = new Set([".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", ".ruff_cache", ".yh-is"]);
const TARAMA_SINIR = 20000;
const LISTE_SINIR = 100;

const gercek = (y) => { try { return fs.realpathSync.native(y); } catch (e) { return null; } };

function icinde(kok, hedef) {
  const g = path.relative(kok, hedef);
  return !path.isAbsolute(g) && g !== ".." && !g.startsWith(".." + path.sep);
}

// İzinli kökün içindeki var olan yolun gerçek hâli; kök dışı (.., başka sürücü, bağ), .git içi ve boş bayt: null.
function coz(kok, istek) {
  const r = String(istek == null ? "" : istek);
  if (!kok || r.indexOf("\0") >= 0) return null;
  const k = gercek(kok);
  const h = k && gercek(path.resolve(k, r));
  if (!h || !icinde(k, h)) return null;
  if (path.relative(k, h).split(path.sep).some((p) => p.toLowerCase() === ".git")) return null;
  return h;
}

// Proje listesi ({ad, kok}) → izinli kökler: var olan klasörler, aynı klasör bir kez.
function kokler(projeler) {
  const gorulen = new Set(), l = [];
  (projeler || []).forEach((p) => {
    const g = p && p.kok ? gercek(p.kok) : null;
    if (!g || gorulen.has(g) || !fs.statSync(g).isDirectory()) return;
    gorulen.add(g);
    l.push({ ad: String(p.ad || path.basename(g)), kok: g });
  });
  return l;
}

const goreli = (kok, tam) => path.relative(kok, tam).split(path.sep).join("/");
const uzanti = (ad) => path.extname(ad).toLowerCase();

function kayit(kok, tam) {
  let s;
  try { s = fs.statSync(tam); } catch (e) { return null; }
  if (!s.isFile() && !s.isDirectory()) return null;
  return { ad: path.basename(tam), yol: goreli(kok, tam), tam, klasor: s.isDirectory(), boy: s.size, zaman: s.mtimeMs };
}

// Tek klasörün içeriği: klasörler önce, sonra ada göre. Kök dışını gösteren bağ listeye girmez.
function listele(kok, istek) {
  const k = gercek(kok), d = coz(kok, istek || "");
  if (!k || !d) return [];
  let adlar;
  try { adlar = fs.readdirSync(d); } catch (e) { return []; }
  return adlar.filter((a) => !ATLA.has(a))
    .map((a) => {
      const y = path.join(d, a);
      const o = coz(k, y) && kayit(k, y);
      return o || null;
    })
    .filter(Boolean)
    .sort((a, b) => Number(b.klasor) - Number(a.klasor) || a.ad.localeCompare(b.ad, "tr"));
}

// Kökteki bütün dosyalar (bağlar izlenmez); sınırı aşarsa kesildi: true.
function tara(kok, sinir) {
  const k = gercek(kok), dosyalar = [], ust = sinir || TARAMA_SINIR;
  if (!k) return { dosyalar, kesildi: false };
  const sira = [k];
  for (let i = 0; i < sira.length; i++) {
    let l;
    try { l = fs.readdirSync(sira[i], { withFileTypes: true }); } catch (e) { continue; }
    for (const d of l) {
      if (ATLA.has(d.name)) continue;
      const y = path.join(sira[i], d.name);
      if (d.isDirectory()) { sira.push(y); continue; }
      if (!d.isFile()) continue;
      if (dosyalar.length >= ust) return { dosyalar, kesildi: true };
      const o = kayit(k, y);
      if (o) dosyalar.push(o);
    }
  }
  return { dosyalar, kesildi: false };
}

// suz: {ara, tur: ".js", sira: "ad" | "buyuk" | "yeni"}
function sec(dosyalar, suz) {
  const s = suz || {};
  const q = String(s.ara || "").trim().toLocaleLowerCase("tr");
  const l = dosyalar.filter((d) => (!q || d.yol.toLocaleLowerCase("tr").includes(q)) && (!s.tur || uzanti(d.ad) === s.tur));
  if (s.sira === "buyuk") l.sort((a, b) => b.boy - a.boy);
  else if (s.sira === "yeni") l.sort((a, b) => b.zaman - a.zaman);
  else l.sort((a, b) => a.yol.localeCompare(b.yol, "tr"));
  return l.slice(0, LISTE_SINIR);
}

// Taramadaki uzantılar, çoktan aza.
function turler(dosyalar) {
  const say = new Map();
  dosyalar.forEach((d) => { const u = uzanti(d.ad); if (u) say.set(u, (say.get(u) || 0) + 1); });
  return [...say].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([tur, adet]) => ({ tur, adet }));
}

const kirinti = (proje, yol) => [proje].concat(String(yol || "").split("/").filter(Boolean)).join(" › ");

module.exports = { coz, kokler, listele, tara, sec, turler, kirinti, uzanti, LISTE_SINIR };
