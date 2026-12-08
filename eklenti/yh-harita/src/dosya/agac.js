// Dosya Merkezi verisi (EKO-KPT-5a): izinli kökler, klasör listesi, tarama, süzme, sıralama, breadcrumb.
// VS Code'a bağlı değil; yalnız okur.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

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

// Öteki makinenin dosyaları (EKO-KPT-13): ana dala girmemiş `yh/<makine>/<id>` uzak izleme dallarında değişenler.
// Yalnız yereldeki git nesneleri okunur (ağa çıkmaz; dalları `yh ekip dinle` getirir).
const git = (kok, args, kodlama) => {
  try {
    return execFileSync("git", args, { cwd: kok, encoding: kodlama, windowsHide: true, timeout: 10000,
      maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "ignore"] });
  } catch (e) { return null; }
};

function buMakine(kok) {
  const ham = String(git(kok, ["config", "--get", "yh.makine"], "utf8") || "").trim() || os.hostname();
  return ham.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "makine"; // ekip.makine_adi ile aynı
}

// Aynı makinede aynı yol birkaç daldaysa en yeni dal kalır. `yh/uzak/…` makine değil, uzaktan koşu sonucudur.
function uzakDosyalar(kok) {
  const refler = git(kok, ["for-each-ref", "--no-merged", "HEAD", "--sort=-committerdate", "--format=%(refname)",
    "refs/remotes/*/yh/*/*"], "utf8");
  if (!refler) return [];
  const biz = buMakine(kok), gorulen = new Set(), l = [];
  for (const ref of refler.split("\n").filter(Boolean)) {
    const makine = ref.split("/")[4];
    if (makine === biz || makine === "uzak") continue;
    const adlar = git(kok, ["diff", "--name-only", "-z", "--relative", "--diff-filter=d", "HEAD..." + ref], "utf8");
    for (const yol of String(adlar || "").split("\0").filter(Boolean)) {
      const anahtar = makine + "\0" + yol;
      if (gorulen.has(anahtar)) continue;
      gorulen.add(anahtar);
      l.push({ ad: path.posix.basename(yol), yol, tam: ref + ":" + yol, klasor: false, makine, ref });
    }
  }
  return l.sort((a, b) => a.makine.localeCompare(b.makine) || a.yol.localeCompare(b.yol, "tr"));
}

// Uzak dosyanın salt okunur kopyasını geçici klasöre yazar (ikili dosya da bozulmaz); olmazsa null.
function uzakKopya(kok, d, hedefKok) {
  const sha = String(git(kok, ["rev-parse", "--verify", "--quiet", d.ref + "^{commit}"], "utf8") || "").trim();
  if (!sha) return null;
  const taban = path.resolve(hedefKok || path.join(os.tmpdir(), "yh-uzak"), d.makine, sha.slice(0, 10));
  const hedef = path.resolve(taban, d.yol);
  if (!icinde(taban, hedef)) return null;
  const icerik = git(kok, ["cat-file", "blob", sha + ":./" + d.yol]);
  if (!icerik) return null;
  try {
    if (!fs.existsSync(hedef)) {
      fs.mkdirSync(path.dirname(hedef), { recursive: true });
      fs.writeFileSync(hedef, icerik, { mode: 0o444 });
    }
  } catch (e) { return null; }
  return hedef;
}

module.exports = { coz, kokler, listele, tara, sec, turler, kirinti, uzanti, uzakDosyalar, uzakKopya, LISTE_SINIR };
