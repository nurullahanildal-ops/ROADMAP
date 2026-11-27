---
tur: plan
dugum: mot-kos-1i
tarih: 2026-11-27
---
# MOT-KOS-1i Uçtan uca: boş örnek projede kurulumdan plan sonuna zincir, kişi gözetiminde (kişi: …)

- Madde: [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1i|MOT-KOS-1i]]
- Kabul: boş klasörden başlayan örnek projede kurulum → başlangıç hattı → maddeler → `/yh-kos` zinciri plan sonuna varır;
  kişi yalnız 3 noktada durdurulur (K-0069); her madde kanıtla kapanır; zincirde bulunan motor hataları bu depoda madde olur.

## Uygulama planı

Gözetim (K-0069): ana noktalarda onay, arada orkestratör kendisi sürer.

1. **Örnek proje:** küçük, yalnız standart kitaplık Python CLI (ör. sıcaklık birim çevirici C/F/K). Boş klasör + `git init`.
   Yer kişiye ONAY 1'de sorulur (öneri: `C:/Projeler/yh-ornek`, kalıcı; geçici seçenek scratchpad).
2. **Keşif:** `yh kur --kesif <yol>` (salt okuma).
3. **ONAY 1 — kurulum planı:** yh-kur §2 biçimi + başlangıç hattının kişi isteyen kısmı tek turda: amaç / kapsam dışı /
   kilometre taşları, ana dallar, kararlar (dil, altyapı), `[arastirma] ag = kapali`, indirme yok.
4. **Kurulum:** `yh init` → `yh uret` → `yh hat kur` → aşamalar (amac, skill, benzer, indirme, dallar, kararlar) ONAY 1
   cevaplarıyla kapanır → fazlı plan (`yh faz ayir|uygula`) ile 5–7 madde, her birinde test komutu.
5. **ONAY 2 — ilk alt ajan devri:** `yh kos sonraki` paketi kişiye gösterilir; onayla zincir başlar.
6. **Zincir:** `/yh-kos` döngüsü (reference/kos.md) durana kadar. Ara DUR'larda (kişi gerekmeyen) orkestratör düzeltir, sürer.
7. **ONAY 3 — plan sonu:** `DUR sırada hazır madde yok`; rapor: madde / deneme / TEKRAR sayısı, ana sohbet baytı / madde,
   DUR nedenleri, test sonucu.
8. **Kapanış:** bulunan hatalar `yh ekle Motor "…" --bulundu MOT-KOS-1i`; ders `yh ders ekle`; kanıtla `yh bitti`.

## Riskler

- Başlangıç hattının test … kapanış aşamaları (MOT-BAS-1g…1o) yoksa kod kapısı açılmayabilir: bulunursa madde açılır,
  zincir dal başına kapıyla ya da elle geçilir, kanıtta yazılır.
- Ağ kapalı: benzer aşaması dış tarama yapamaz; iç taramayla kapanır, kanıtta yazılır.
- Alt ajan çağrısı context-mode kancası yüzünden auto modda ilk denemede reddedilebilir (MOT-KOS-1a); aynı girdiyle ikinci deneme.
- Bağlam ≥ %70: zincir devir kartıyla durur; sonraki oturum kaldığı yerden sürer (madde açık kalır).
- Örnek projeye yazılan dosyalar bu depoya girmez (CLAUDE.md: belli projeye ait ad / yol bu depoya girmez).
