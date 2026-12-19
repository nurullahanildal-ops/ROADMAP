---
description: Yol haritası — yeni fikir: notu al, plan için gereken soruları sor, sonra araştırıp haritaya yerleştir
argument-hint: "<fikir notu>"
---

`yh` skill'ini izle; fikir hattı `reference/fikir.md`. Girdi: `$ARGUMENTS`

Boşsa: `yh sor fikirler`, hangisinin süreceğini sor; dur.

**Plan mode:** önce `EnterPlanMode`. Plan mode'da yalnız okunur: harita, fikir kartı, karar, not ve kaynak dosyalarına yazılmaz.
Yazım onaydan sonra (`ExitPlanMode`) başlar.

**Vekil (F-0084):** her AskUserQuestion'dan önce süzgeç; vekil açıksa (`reference/beyin.md`) iç soruyu kendin karara bağla,
yalnız `SOR` gelen kritik soruyu düz dille sor.

Plan mode'da (salt okuma):
1. Notu ayrıştır: kısa başlık, amaç, kabul, boyut, alan. Bu sohbette önceki yh çıktısına bağlı mı bak.
1a. **Hedef motor (F-0062):** `yh proje coz "<not>"`. `hedef:` çıkarsa fikir o motorundur: 2.–8. adımlar hedefin haritasında
   yürür (`yh --kok <hedef kök> sor benzer …`), kart `yh fikir "<başlık>" --motor <ad> …` ile açılır (kaynak izi sürücüde);
   sürücünün haritasına fikir ya da madde yazılmaz. `yazılmaz` → hiçbir şey yazma, `/yh-kur` öner, dur. `belirsiz` → 4. adımdaki
   seçim sorusuna motor seçeneği olarak girer. `bulunamadı` / motor yok → olağan akış.
1b. **Çok işli not:** not birden çok bağımsız iş içeriyorsa (ayrı amaç / kabul) bölünür: her iş ayrı fikir ya da var olan maddeye ek
   (`yh sor benzer` sonucuna göre). Bölme planda gösterilir; kişiye tek soru: "N işe bölelim mi?" (önerilen: böl; seçenekler: böl / tek fikir).
   İş başına ayrı soru açılmaz. Onaydan sonra her iş için 8. adım ayrı yürür.
2. `yh sor benzer "<not>"`: aynı iş haritada varsa yeni fikir açma; `/yh <not>` gibi o maddeye ek say ve bunu planda yaz.
3. Merdiven (`reference/fikir.md`) yalnız okuyarak yürür: iç tarama, kod araması, hazır depo README / API. `yh fikir` kartı
   açılmaz; bulgu planda tutulur. Durulan basamak ve depo kararları (kullan / uyarla / ilham / reddet) plana yazılır.
4. **Öneri listesi (soru yok):** merdiven bitince kişiye sohbette önce iki numaralı liste ver:
   - *Araştırma sonuçları:* basamak başına bulgu, tek satır (iç madde / kod yeri / depo: ad, lisans, yıldız, uyum).
   - *Öneriler:* sıralı, önerilen önde, en çok 5. Her biri `kullan` (hazır depo / platform olduğu gibi), `uyarla` (parça alma,
     lisans + indirme onayı) ya da `kendimiz` (en küçük yeni yapı); bulgudan tek satır gerekçe (depo, lisans, boyut etkisi).
   Sonra tek seçim sorusu: "Hangi öneriler sürsün?" (AskUserQuestion, `multiSelect`, seçenek = öneri, önerilen önde). Önce süzgeç:
   `yh sor --kisiye "<soru>" --secenek a --secenek b --oneri a --konu fikir` (madde yoksa `--dugum` verme; süzgeç yalnız olay günlüğüne yazar).
   CEVAP / OTONOM gelirse sorma, o cevabı kullan. Tek öneri varsa ya da karar tek yönlüyse soru açılmaz, o öneri seçilmiş sayılır.
5. **Soru turu (seçilen önerilere göre):** yalnız seçilen önerilerin açık bıraktığı noktalar sorulur: amaç / kabul ölçütü,
   boyut (S M L XL), alan (kategori › alan), öncelik ya da neye bağlı; `uyarla` seçildiyse lisans + indirme onayı. En çok 4 soru,
   her biri en çok 3 seçenek, önerilen önde. Notta yazan ve 4. adımda cevaplanan sorulmaz. Her soru aynı süzgeçten (`--konu fikir`):
   - CEVAP / OTONOM: sorma, o cevabı kullan.
   - SOR gelenleri tek turda AskUserQuestion ile sor. Cevaplar plana yazılır; `yh karar` henüz çalışmaz.
6. Planı `ExitPlanMode` ile sun: başlık, amaç, kabul, boyut, alan, durulan basamak, öneri listesi ve seçilen öneriler, yapı taslağı
   (alt dallar 3–6 iç adım + zorunlu `teslimat_kapisi::`; >6 adımsa 2 sıralı alt dala bölünür; yalnız seçilen önerilerden), soru cevapları. Onay yoksa hiçbir şey yazılmaz.

Onaydan sonra (yazım):
7. Her cevap: `yh karar "<soru>" --cevap "<cevap>" --konu fikir`.
8. `yh fikir "<başlık>" --kaynak kisi --amac "…" --boyut <B> [--alan <KAT-ALAN>]` → kartı plandaki bulguyla doldur →
   `yh fikir dogrula F-NNNN` → `yh fikir yerlestir F-NNNN`.
   **Yeni alan:** plandaki alan haritada yoksa önce `yh alan <KAT-ALAN> "<başlık>" --kategori <KAT>
   [--kilometre <ad>]` ile aç. Açılmazsa `yerlestir` kod öneki bilinen kategoriyse alanı kart adıyla kendisi açar
   (`alan açıldı:` satırı), değilse tam `yh alan` komutunu verip durur.
9. Kişiye kısa: fikir kimliği, yerleşen madde(ler), hangi cevabın neyi değiştirdiği.
   Sonra `yh sor fikirler F-NNNN` çıktısını ekle: yerleştiği maddeler ve ilerleme (k / n bitti).

Bu sohbette sonra gelen `/yh <not>` bu fikre ek sayılır.

Sonunda `yh devir` çıktısını olduğu gibi cevabın sonuna koy.
