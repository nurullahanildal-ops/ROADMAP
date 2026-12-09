// Canlı operasyon paneli (kokpit "Canlı koşu"): `yh operasyon --json` modelini çeker, kontrolleri `yh operasyon kontrol`
// ile var olan YH işlemlerine iletir. Saf işlevler (vscode gerekmez); eklenti bağlar, node ile sınanır.
"use strict";

const EYLEMLER = ["baslat", "dur", "duraklat", "devam", "denetle"];
// Kişinin gördüğü durum (eski durum üzerinden işlem yapılmasın diye motora gider); listede yoksa gönderilmez.
const DURUMLAR = ["calisiyor", "bosta", "durduruluyor", "duraklatiliyor", "duraklatildi", "durdu", "sorun", "cevrimdisi"];
const KAPSAM_RE = /^(?:hepsi|[a-z0-9][a-z0-9_-]{0,40})$/;

function operasyonKomutu(kok) {
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "operasyon", "--json"];
}

// Kontrol: eylem ve kapsam beyaz listeden; başka alan komuta girmez.
function opKontrolKomutu(kok, c) {
  if (!c || !EYLEMLER.includes(String(c.eylem)) || !KAPSAM_RE.test(String(c.kapsam || ""))) return null;
  const g = DURUMLAR.includes(String(c.gordugu || "")) ? ["--gordugu", String(c.gordugu)] : [];
  return ["-3.12", "-m", "yolharitasi", "--kok", kok, "operasyon", "kontrol", String(c.eylem), "--kapsam", String(c.kapsam), ...g, "--json"];
}

// Açık onay isteyen kontroller: her Durdur, bütün makineleri duraklatma. Dönüş null = onaysız gider.
function opOnay(c) {
  if (!c) return null;
  const hepsi = c.kapsam === "hepsi";
  if (c.eylem === "dur") {
    return {
      metin: hepsi ? "Bütün bilgisayarlardaki koşu güvenli biçimde durdurulsun mu?" : c.kapsam + " bilgisayarındaki koşu güvenli biçimde durdurulsun mu?",
      ayrinti: "Eldeki iş bitince durur; çalışan test, commit ya da birleştirme kesilmez, çalışma ağacı silinmez. " +
        "Durduğu doğrulanana kadar panel \"Durduruluyor\" gösterir.",
      dugme: hepsi ? "Hepsini durdur" : "Durdur",
    };
  }
  if (c.eylem === "duraklat" && hepsi) {
    return {
      metin: "Bütün bilgisayarlardaki çalışan işler duraklatılsın mı?",
      ayrinti: "Her iş ara kayıtla bırakılır, sürücü durur; Devam ettir ile kaldığı yerden sürer.",
      dugme: "Hepsini duraklat",
    };
  }
  return null;
}

// Komut çıktısının son JSON satırı; okunamazsa null.
function sonJson(cikti) {
  try { return JSON.parse(String(cikti || "").trim().split(/\r?\n/).pop()); } catch (e) { return null; }
}

// Uyarlanabilir yenileme: aynı anda tek `yh operasyon` (sürerken gelen istek bir kez sona eklenir), iki çekim arası en az
// `enAz` ms. Koşu sürerken `hizli`, dururken `yavas` aralıkla kendiliğinden çeker; panel görünmüyorsa çekmez.
// cek(bitti): modeli çeker, bitince bitti(model | null) çağırır. saat / zamanla: sınama için.
function opYenileyici(cek, secenek) {
  const s = Object.assign({ enAz: 4000, hizli: 10000, yavas: 30000 }, secenek || {});
  const saat = s.saat || Date.now;
  const zamanla = s.zamanla || setTimeout;
  const iptal = s.iptal || clearTimeout;
  let suruyor = false, bekliyor = false, son = 0, zaman = null, canli = false, kapali = false;
  const gorunur = s.gorunur || (() => true);
  function planla(ms) {
    if (kapali) return;
    if (zaman) iptal(zaman);
    zaman = zamanla(() => { zaman = null; tetikle(); }, Math.max(0, ms));
    if (zaman && zaman.unref) zaman.unref(); // VS Code kapanırken / sınamada süreci açık tutmaz
  }
  function tetikle(zorla) {
    if (kapali) return false;
    if (suruyor) { bekliyor = true; return false; }
    const kalan = son + s.enAz - saat();
    if (!zorla && kalan > 0) { planla(kalan); return false; }
    if (!zorla && !gorunur()) { planla(s.yavas); return false; }
    suruyor = true; son = saat();
    cek((model) => {
      suruyor = false;
      if (model && model.genel) canli = ["calisiyor", "durduruluyor", "sorun"].includes(model.genel.durum);
      if (bekliyor) { bekliyor = false; planla(s.enAz); } else planla(canli ? s.hizli : s.yavas);
    });
    return true;
  }
  return { tetikle, kapat: () => { kapali = true; if (zaman) iptal(zaman); }, durum: () => ({ suruyor, bekliyor, son, canli }) };
}

module.exports = { EYLEMLER, DURUMLAR, operasyonKomutu, opKontrolKomutu, opOnay, sonJson, opYenileyici };
