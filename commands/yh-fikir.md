---
description: Yol haritası — yeni fikir: notu al, plan için gereken soruları sor, sonra araştırıp haritaya yerleştir
argument-hint: "<fikir notu>"
---

`yh` skill'ini izle; fikir hattı `reference/fikir.md`. Girdi: `$ARGUMENTS`

Boşsa: `yh sor fikirler`, hangisinin süreceğini sor; dur.

**Plan mode:** önce `EnterPlanMode`. Plan mode'da yalnız okunur: harita, fikir kartı, karar, not ve kaynak dosyalarına yazılmaz.
Yazım onaydan sonra (`ExitPlanMode`) başlar.

Plan mode'da (salt okuma):
1. Notu ayrıştır: kısa başlık, amaç, kabul, boyut, alan. Bu sohbette önceki yh çıktısına bağlı mı bak.
1b. **Çok işli not:** not birden çok bağımsız iş içeriyorsa (ayrı amaç / kabul) bölünür: her iş ayrı fikir ya da var olan maddeye ek
   (`yh sor benzer` sonucuna göre). Bölme planda gösterilir; kişiye tek soru: "N işe bölelim mi?" (önerilen: böl; seçenekler: böl / tek fikir).
   İş başına ayrı soru açılmaz. Onaydan sonra her iş için 7. adım ayrı yürür.
2. `yh sor benzer "<not>"`: aynı iş haritada varsa yeni fikir açma; `/yh <not>` gibi o maddeye ek say ve bunu planda yaz.
3. Merdiven (`reference/fikir.md`) yalnız okuyarak yürür: iç tarama, kod araması, hazır depo README / API. `yh fikir` kartı
   açılmaz; bulgu planda tutulur. Durulan basamak ve depo kararları (kullan / uyarla / ilham / reddet) plana yazılır.
4. Plan için eksikleri soru yap (en çok 4; her biri en çok 3 seçenek, önerilen önde): amaç / kabul ölçütü, boyut (S M L XL),
   alan (kategori › alan), öncelik ya da neye bağlı. Notta yazanı sorma. Her soru önce süzgeçten:
   `yh sor --kisiye "<soru>" --secenek a --secenek b --oneri a --konu fikir` (madde yoksa `--dugum` verme; süzgeç yalnız olay günlüğüne yazar).
   - CEVAP / OTONOM: sorma, o cevabı kullan.
   - SOR gelenleri tek turda AskUserQuestion ile sor. Cevaplar plana yazılır; `yh karar` henüz çalışmaz.
4b. **Son soru turu (araştırmadan sonra):** merdiven bitince bulgular seçenek olur; en çok 4 soru, her biri en çok 3 seçenek:
   `kullan` (hazır depo / platform olduğu gibi), `uyarla` (parça alma, lisans + indirme onayı), `kendimiz` (en küçük yeni yapı).
   Her seçeneğe bulgudan tek satır gerekçe (depo, lisans, boyut etkisi); önerilen önde. Aynı süzgeç (`--konu fikir`); CEVAP / OTONOM sorulmaz.
   Karar tek yönlüyse (tek depo, tek yol) soru açılmaz. 4. adımdaki soruyla aynısı tekrar sorulmaz.
5. Planı `ExitPlanMode` ile sun: başlık, amaç, kabul, boyut, alan, durulan basamak, depo kararları, yapı taslağı (dallar ve
   maddeler), soru cevapları (iki tur). Onay yoksa hiçbir şey yazılmaz.

Onaydan sonra (yazım):
6. Her cevap: `yh karar "<soru>" --cevap "<cevap>" --konu fikir`.
7. `yh fikir "<başlık>" --kaynak kisi --amac "…" --boyut <B> [--alan <KAT-ALAN>]` → kartı plandaki bulguyla doldur →
   `yh fikir dogrula F-NNNN` → `yh fikir yerlestir F-NNNN`.
8. Kişiye kısa: fikir kimliği, yerleşen madde(ler), hangi cevabın neyi değiştirdiği.
   Sonra `yh sor fikirler F-NNNN` çıktısını ekle: yerleştiği maddeler ve ilerleme (k / n bitti).

Bu sohbette sonra gelen `/yh <not>` bu fikre ek sayılır.

Sonunda `yh devir` çıktısını olduğu gibi cevabın sonuna koy.
