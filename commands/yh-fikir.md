---
description: Yol haritası — yeni fikir: notu al, plan için gereken soruları sor, sonra araştırıp haritaya yerleştir
argument-hint: "<fikir notu>"
---

`yh` skill'ini izle; fikir hattı `reference/fikir.md`. Girdi: `$ARGUMENTS`

Boşsa: `yh sor fikirler`, hangisinin süreceğini sor; dur.

1. Notu ayrıştır: kısa başlık, amaç, kabul, boyut, alan. Bu sohbette önceki yh çıktısına bağlı mı bak.
2. `yh sor benzer "<not>"`: aynı iş haritada varsa yeni fikir açma; `/yh <not>` gibi o maddeye ek say ve bunu söyle.
3. Plan için eksikleri soru yap (en çok 4; her biri en çok 3 seçenek, önerilen önde): amaç / kabul ölçütü, boyut (S M L XL),
   alan (kategori › alan), öncelik ya da neye bağlı. Notta yazanı sorma. Her soru önce süzgeçten:
   `yh sor --kisiye "<soru>" --secenek a --secenek b --oneri a --konu fikir` (madde yoksa `--dugum` verme).
   - CEVAP / OTONOM: sorma, o cevabı kullan.
   - SOR gelenleri tek turda AskUserQuestion ile sor. Her cevabı `yh karar "<soru>" --cevap "<cevap>" --konu fikir` ile yaz.
4. Sonra: `yh fikir "<başlık>" --kaynak kisi --amac "…" --boyut <B> [--alan <KAT-ALAN>]` → merdiven → kartı doldur →
   `yh fikir dogrula F-NNNN` → `yh fikir yerlestir F-NNNN`.
5. Kişiye kısa: fikir kimliği, yerleştiği madde(ler), hangi cevabın neyi değiştirdiği.

Bu sohbette sonra gelen `/yh <not>` bu fikre ek sayılır.

Sonunda `yh devir` çıktısını olduğu gibi cevabın sonuna koy.
