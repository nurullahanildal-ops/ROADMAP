---
description: Yol haritası — soru: ters giden konuyu kanıt ve soru turuyla teşhis et, çözümü fikre devret
argument-hint: "<şikâyet: yavaşlık, tekrar eden hata, şaşan plan …>"
---

`yh` skill'ini ve `skills/yh/reference/sorgula.md`'yi izle. Girdi: `$ARGUMENTS`

Boşsa: kişiye tek soru: "Ters giden ne?"; dur.

**Plan mode:** önce `EnterPlanMode`. Teşhis salt okunur; karar, fikir kartı ve sorgu kaydı yazımı onaydan sonra (`ExitPlanMode`).

Plan mode'da (salt okuma):
1. **Teşhis özeti:** `yh teshis "<şikâyet>"` (jeton harcamaz, en çok 4 KB). Her ölçünün kanıt satırı `· satır N, M` ile günlük satırını verir;
   konuyla ilgili ölçüler önde. Komut yoksa `yh kos olcum` ile yetin ve bunu planda yaz. Ham günlüğü okuma.
2. **Kök neden:** özetten kök neden adaylarını çıkar. Her aday JSON bulgu:
   `{"mercek": "teshis", "onem": "...", "baslik": "...", "kanit": "olaylar.jsonl:<satır>", "oneri": "..."}`.
   Kanıt tek satır: özetteki satır numarasından biri (`olaylar.jsonl:11`). Kanıtı olmayan aday yazılmaz; tahmin bulgu değildir. Belirti ile kök nedeni ayır (yavaşlık belirti, büyüyen paket kök neden).
3. **Soru turu:** kanıtın çözmediği noktalar ve çözüm seçimi için en çok 4 soru, her biri en çok 3 seçenek, önerilen önde.
   Her soru önce süzgeçten: `yh sor --kisiye "<soru>" --secenek a --secenek b --oneri a --konu teshis`.
   CEVAP / OTONOM gelen sorulmaz; SOR gelenler tek turda AskUserQuestion ile. Şikâyette yazanı sorma.
4. Planı `ExitPlanMode` ile sun: şikâyet, ölçüler (kanıtlı), kök neden bulguları, soru cevapları, çözüm yolu
   (fikre devir mi, tek düzeltme mi). Onay yoksa hiçbir şey yazılmaz.

Onaydan sonra (yazım):
5. Bulguları dosyaya yaz, `yh sorgula bulgu --dosya <bulgular.json>`: sorgula kaydına `mercek: teshis` ile girer, kanıtsız düşer.
6. **Fikre devir:** çözüm planlanacak işse `yh sorgula uygula --cevap S-xxxxxx=fikir`: karar yazılır, düzeltme maddesi yerine
   F-NNNN fikir kartı açılır. Tek küçük düzeltmeyse `=öneri`. Her öteki cevap `yh karar "<soru>" --cevap "<cevap>" --konu teshis`.
7. Kişiye kısa: kök neden (tek cümle, kanıtıyla), yazılan kararlar, açılan fikir kartı. Kart açıldıysa sonraki adım:
   `/yh-fikir F-NNNN` (araştır, doğrula, yerleştir).

Sonunda `yh devir` çıktısını olduğu gibi cevabın sonuna koy.
