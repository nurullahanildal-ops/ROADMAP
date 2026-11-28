# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%77 bitti** (356 / 459) · v1.0 %50 · bitiş ~1 gün

**Kilometre taşları:** ~~v0.1 Özel yetenek reposu~~ · v1.0 Açık sürüm %50

▶ **Şimdi:** [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|YAY-HER-1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · Yayın › Herkese açık sürüm › 1 › 1m
**Sıradaki:** 2. [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36c|MOT-HRT-36c]] · 3. [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-51|MOT-KOS-51]] · 4. [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36a|MOT-HRT-36a]]
**Bekleyen sorular (1):** [[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n-3|YAY-HER-1n-3]]
**Açık sorunlar (2):** [[S-0038 Kurtarılan hâlde 4 test kırık (kayıp hâlde de vard|S-0038]] · [[S-0039 YAY-HER-1n-3 Yazılan ad ve adres gizlilik denetimi|S-0039]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~2 gün · güven orta (365 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %76"]
  P --> K1["Eklenti %77"]
  P --> K2["Yayın %93"]
  M0(["v0.1 Özel yetenek reposu ✓"])
  M1(["v1.0 Açık sürüm"])
  M0 --> M1
```

<details><summary>İşaretler</summary>

| Görünüm | Anlamı |
|---|---|
| ~~1a Başlık~~ | bitti |
| -- 1b Başlık · sıra 3 | yarım: başlandı, bitmedi |
| ★ 4 Başlık · sıra 12 | yeni (son 7 gün), sıraya girdi |
| ▶ 2 Başlık · sıra 1 | **şimdi**: kaldığımız yer |
| ❓ 2a Başlık | kişi kararı bekliyor |
| ⛔ 3 Başlık · sıra — | engelli (sorun notuna bağlı) |
| 5 Başlık · sıra 18 | bekliyor |

</details>

## İçindekiler

### Motor

- ~~[[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (1. parça)]]~~
- ~~[[Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (2. parça)]]~~
- ~~[[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (3. parça)]]~~
- ~~[[Başlangıç hattı 4 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (4. parça)]]~~
- -- **[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (5. parça)]]**
  - ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-27|27 Yarım hat zinciri bitiş kartına varmıyor: test komutu olmayan projede taban adımı hep bayat kalıyor]]~~
  - [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-28|28 Sapma: yarim mimari / backend / yapi düz çalışınca zincire yazılmıyor, bitiş kartı 'Eksik' diyor; skill komutları kayıt yazmıyor (quest3_kask denemesi)]] · sıra 32
  - [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-29|29 Sapma: ağaç adımı aynı başlıklı kardeş maddeler üretiyor; sorgu taraması 17 yinelenen, 5 soruyu onay turuna yığıyor (quest3_kask denemesi)]] · sıra 33
  - ★ [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30|30 Deney ve araçlar]] · sıra 34
    - ★ [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30a|30a Dal aracı geçici depoda deney: etkileşimsiz kullanım, uzak depo yokken davranış, birleştirme ve geri alma]] · sıra 34
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-30b|30b Araç denetimi: dal aracı, uvx, npx var mı; yoksa Türkçe kurulum adımı, kurmaz sorar]] · sıra 35
  - ★ [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-37|37 Güvenlik kaydı]] · sıra 50
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37a|37a Sorun türü guvenlik + ciddiyet (kritik, yüksek, orta, düşük); kritik engel + P0, öteki kayıt]] · sıra 50
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37b|37b yh guvenlik liste: açık, düzeldi, doğrulandı]] · sıra 51
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-37c|37c Kos işçi paketi ve skill kuralı: yolda görülen açık kaydedilir]] · sıra 52
- **[[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (6. parça)]]**
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31|31 Envanter, salt okuma]] · sıra 36
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31a|31a Dallar, stash, worktree, commit'siz iş: önde ve geride, birleşmiş mi, yaş, dosyalar]] · sıra 36
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31b|31b Kopya ve yedek klasörler: ad deseni ve dosya karması ile ana kodda olmayan ya da farklı dosyalar]] · sıra 37
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31c|31c Ölü kod: Python için vulture, JS ve TS için knip; özet haritaya]] · sıra 38
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-31d|31d Kopya kod: jscpd ile kopyala yapıştır kümeleri]] · sıra 39
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32|32 Kayıpsızlık güvencesi]] · sıra 40
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32a|32a Yıkıcı adımdan önce arşiv etiketleri ve bir kez tüm geçmişin bundle yedeği]] · sıra 40
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32b|32b Topla doğrula: her eski uç commit etiketle erişilebilir mi, değilse dur]] · sıra 41
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-32c|32c Topla geri: etiketten dönüş, dal aracının geri alması varsa o]] · sıra 42
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-33|33 Öneri ve tek soru]] · sıra 43
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-33a|33a Kalem başına öneri: birleştir, taşı, arşivle ve sil, dondur, kişiye; ölü ve kopya kod madde olur]] · sıra 43
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34|34 Uygula]] · sıra 44
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34a|34a Onaylı kalemler sırayla, her adımdan sonra taban testleri; kırmızıda adım geri alınır, sorun açılır]] · sıra 44
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-34b|34b Ölü kod silme grup başına tek commit, mesajda geri alma yolu; testler yeşilse]] · sıra 45
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35|35 Görünüm ve belge]] · sıra 23
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35a|35a Kokpit toplama paneli: envanter sayıları, öneriler, onay düğmeleri]] · sıra 23
    - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-35b|35b Tasarım belgesine Toplama bölümü ve başvuru notu]] · sıra 24
  - ★ [[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36|36 Kurulum ve yarım proje akışına bağlama]] · sıra 46
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36a|36a Yarım hat sırasına toplama envanteri ve toplama adımı; ayıklama dal kalemlerini devreder]] · sıra 46
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36b|36b Keşfe git durumu satırı ve kurulum planına düğmeler ve araç kurulum sorusu]] · sıra 47
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36c|36c Kurulum sonrası ve ilk koşu sonunda koşu sonu özeti bir kez gösterilir]] · sıra 48
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-36d|36d Testler ve belge: yarım hat sıra eşlemesi, keşif git satırı, kurulum akışı]] · sıra 49
- **[[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (7. parça)]]**
  - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38|38 Kurulumda tarama]] · sıra 53
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38a|38a Hat guvenlik aşaması (şablonda aşama, testten sonra) + yh guvenlik tara]] · sıra 53
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38b|38b gitleaks / osv-scanner kuruluysa çalışır, çıktı bulguya döner; kurulum kişiye]] · sıra 54
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-38c|38c Yarım proje zincirine tarama adımı]] · sıra 55
  - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39|39 Sonda genel denetim]] · sıra 56
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39a|39a Son evre maddesi şablondan; kapsam sorusu her zaman kişiye (kayıtlı açıklar + tam denetim, yalnız kayıtlılar, atla)]] · sıra 56
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39b|39b Skill kurulu mu bak; değilse kurulum onayı (proje ya da global)]] · sıra 57
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39c|39c yh guvenlik paket: kayıtlı açıklar + kapsam + repo dışı çıktı dizini istemi, yalnız kişinin kendi kodu]] · sıra 58
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-39d|39d yh guvenlik al: findings.json eşle, yeni sorun aç, kanıtla kapat; örnek findings.json ile testler]] · sıra 59
  - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40|40 Faktör planı çatısı]] · sıra 25
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40a|40a Şablonda faktör tablosu (mimari, teknoloji, backend, uiux) + bölüm başlıkları]] · sıra 60
    - ★ [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40b|40b yh hat planlar komutları: planlar klasöründe dosya, tek tur onay, imza]] · sıra 61
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40c|40c Onaylı bölüm dal maddelerine kaynak olur; yh hat maddeler bundan beslenir]] · sıra 25
- **[[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (8. parça)]]**
  - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41|41 Yarım projede]] · sıra 62
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41a|41a Mimari, backend ve yapı bulguları plan taslağına (var olan, öneri, değişim maliyeti)]] · sıra 62
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41b|41b Boşluk analizine planlar aşaması]] · sıra 63
  - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-42|42 Testler ve belge]] · sıra 64
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-42a|42a Testler ve TASARIM bölümü]] · sıra 64
  - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43|43 Üretim]] · sıra 65
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43a|43a Yön seçimi: hat kararlar istem genişler, amaçtan 3 yön, tek soru]] · sıra 65
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43b|43b tokens.json + theme.css + BRAND.md; OKLCH merdiveni; stdlib]] · sıra 66
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43c|43c WCAG kontrast kapısı: metin ve arka plan çifti en az 4.5]] · sıra 67
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43d|43d Kurulu brandkit ya da ui-ux-pro-max skill'e devir + yh doğrulaması]] · sıra 68
  - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44|44 Sürekli güncelleme]] · sıra 69
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44a|44a Sürüm + brandkit bağı: tasarım ayarında yol ve sürüm, maddelerde brandkit alanı]] · sıra 69
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44b|44b Sürüm değişince brandkit bağlı UI maddelerine gözden geçir maddesi]] · sıra 70
    - ★ [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44c|44c UI/UX faktör planına bağ; bilinen kontrast değerleriyle testler]] · sıra 71
- ~~[[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir]]~~
- ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni|Beyin ve devir (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm — projeyi baştan sona görmek|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (3. parça)]]~~
- ~~[[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita]]~~
- ~~[[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (2. parça)]]~~
- ~~[[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (3. parça)]]~~
- ~~[[Harita 4 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (4. parça)]]~~
- ~~[[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (5. parça)]]~~
- ~~[[Harita 6 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (6. parça)]]~~
- -- **[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (7. parça)]]**
  - -- [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19|19 Not okuyucu panel içinde: not gövdesi, bağ gezintisi, geri bağlantı (F-0019)]] · sıra 72
    - ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19a|19a Eklenti not isteği: yol doğrulama (yalnız yol-haritasi/ ve ek kasalar), ön bilgi atılır, alanlar sadeleşir; kokpit.js küçük md çizici; node sınaması (test)]]~~
    - -- [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19b|19b Bağ çözümü: [[ad]], [[ad#bölüm]], [[ad|takma]] dosya adıyla; tıklayınca panelde açılır; Geri / İleri; çözülmeyen soluk (test)]] · sıra 79
      - ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19b-1|19b-1 Bağ çözücü: [[ad]], [[ad#bölüm]], [[ad|takma]] dosya adıyla yola çözülür; çözülmeyen işaretlenir (test)]]~~
      - ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19b-2|19b-2 Okuyucuda bağ çizimi: tıklayınca panelde açılır, bölüme kayar, çözülmeyen soluk (test)]]~~
      - ★ [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19b-3|19b-3 Okuyucu Geri / İleri: gezinti geçmişi, düğmeler, uçlarda kapalı (test)]] · sıra 79
    - ★ [[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19c|19c Geri bağlantılar: bu nota bağlanan notlar; önbellek, dosya değişince düşer (test)]] · sıra 72
    - ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-19d|19d Okuyucuda Editörde aç düğmesi; madde ayrıntısındaki karar / sorun / ders okuyucuda açılır (test)]]~~
  - ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-20|20 Notlarda arama panelde]]~~
  - ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-21|21 Canlı adımlar panelde]]~~
- -- **[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (8. parça)]]**
  - ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-22|22 BEYİN salt okuma panelde]]~~
  - ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-23|23 Obsidian izlerini sil]]~~
  - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-24|24 Uçtan uca Obsidian'sız]] · sıra 73
    - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-24a|24a Obsidian kapalıyken kabul yolu panelden yürür; kurulu eklenti yenilenir (kişinin gözü)]] · sıra 73
  - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-25|25 Sorgu düzeltmesi: Motor MOT-HRT-15b için 'amaca bağlanmıyor' diyor. Bu yanıltıcı: soru kartı amaçt]] · sıra 74
  - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-26|26 Eklenti cevap sonucunu panele geri yollasın (cevapsonuc: gönderildi / hata)]] · sıra 75
  - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27|27 Komut haritası tek kaynak: komut ön bilgisi ve akış tarifleri motor verisinde, haritaveri komutlar alanı (test)]] · sıra 76
    - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27a|27a Panelde Komutlar sekmesi: komut, ne yapar, ne zaman; tarifler adım adım, sıradaki komut vurgulu, kopyala düğmesi (test)]] · sıra 76
    - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27b|27b Komut sadeleşmesi: yh-kos gece ve yh-yapilanlar tum; eski adlar takma ad, kurulu kopyalar güncel (test)]] · sıra 77
    - ★ [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27c|27c Buradan başla kartı, README ve TASARIM komut tablosu aynı kaynaktan; her komut haritada (test)]] · sıra 78
  - ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-28|28 Panelde soru cevabı ve canlı ajan: kişinin 2026-11-28 bildirdiği üç kusur]]~~
- -- **[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (9. parça)]]**
  - ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-29|29 Metro ağacı ve sürüklenir paneller: kişinin 2026-11-28 isteği]]~~
  - ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-30|30 Canlı Buradasın: metro haritada koşunun maddesi]]~~
  - ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-31|31 Canlı koşu kartında Durdur düğmesi]]~~
  - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33|33 Motor komutları: commit, birleştir, push, depo aç]] · sıra 26
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33a|33a Commit önerisi: madde başına grup ve mesaj, sahipsiz grup, gizli dosya engeli; salt okuma]] · sıra 80
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33b|33b Commit uygula: madde başına commit, sahipsiz dosya yalnız kişi derse]] · sıra 81
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33c|33c Birleştir: çakışmayı dokunmadan sına, arşiv etiketi, ana dala birleştir; çakışmada geri al ve anlat]] · sıra 26
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33d|33d Push: uzak depo ve önde commit sayısı; birleşmemiş gece dalında kapalı; force yok]] · sıra 82
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-33e|33e Özel depo aç: gh ile gizli depo ve uzak bağlantı; gh yoksa Türkçe adımlar]] · sıra 83
  - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34|34 Eklenti ve kokpit düğmeleri]] · sıra 27
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34a|34a Kokpit koşu sonu panelinde dört düğme; kapalıysa nedeni yazılı]] · sıra 27
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34b|34b Eklentide dört yeni mesaj, onay penceresi ve argüman doğrulama]] · sıra 28
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-34c|34c Testler: geçici depo ve yerel uzak depo, eklenti komut kurucuları, kokpit]] · sıra 29
  - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-35|35 Belge: kişi düğmesi kişinin onayıdır]] · sıra 84
    - [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-35a|35a Tasarım belgesi onay ve koşu bölümleri ile koşu başvurusu notu]] · sıra 84
- **[[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (10. parça)]]**
  - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36|36 Tek tık hesap geçişi: kokpitten öbür Claude hesabına geç, iş ara kayıttan sürer]] · sıra 2
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36a|36a Kurulum eşitleme: kur_kullanici.py --hesap DIZIN yh komut, skill ve kancaları her hesaba kurar; eksik hesap kos durum ve kokpitte uyarı (test)]] · sıra 4
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36b|36b Pano verisi: hesaplar alanı (etiket, 5 saat / hafta, sıfırlanma, kurulu mu, şu anki) (test)]] · sıra 5
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36c|36c Eklenti: kokpitte hesap seçici; tık = ara kayıt + CLAUDE_CONFIG_DIR ayarı + yeni sohbet + /yh KOD hazır, kişi Enter'a basar (node sınaması + elle deneme)]] · sıra 2
  - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37|37 Kokpitte Duraklat ve Devam et: başlamış maddeyi hemen ara kayıtla bırak, sonra sür]] · sıra 6
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37a|37a Motor: yh duraklat / yh devam, işaret dosyası, canlı kayıtta duraklatıldı, olaylar (test)]] · sıra 6
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37b|37b Kanca: PreToolUse tüm araçlarda işarete bakar, yh ara dışını reddeder (alt ajan dahil), ara kayıt yazılınca continue:false (test)]] · sıra 7
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37c|37c Sürücü: duraklatılan işçi deneme sayılmaz, sürücü durur; kancasız hesapta süre sonunda işçi sonlanır, mekanik ara kayıt (test)]] · sıra 8
    - ★ [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37d|37d Eklenti ve kokpit: canlı bantta Duraklat ve Devam et, Duraklatıldı durumu, Devam et hesap seçebilir (kokpit testi)]] · sıra 9
- -- **[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (1. parça)]]**
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-1|1 Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003)]]~~
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-2|2 kos: baglam.json /clear sonrası eski oturumdan kalıyor; SessionStart sıfırlasın ya da kos oturum kimliğini denetlesin]]~~ (iptal)
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-3|3 kos: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durur; tek tur içinde ölçüm güncellenmez (yalnız Stop kancası yazar)]]~~
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-4|4 yh-isci alt ajan tipi: sözleşme sistem isteminde, Agent istemi yalnız paket (~600 bayt)]]~~
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-5|5 Orkestratör hafif modelde: /yh-kos komutu sonnet ile koşar, işi alt ajanlar yapar]]~~
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-6|6 Alt ajan çıkışı tek satır; kanıt motorda (yh bitti), kaydet özeti kısalır]]~~
  - ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-7|7 Küçük maddeleri grupla: aynı alan + aynı model/efor + küçük boyut 2-3 madde tek alt ajana]]~~
  - ★ [[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-51|51 Çözüm: Kurtarılan hâlde 4 test kırık (kayıp hâlde de vardı): test_kalip DersDongusu 2 hata (MOT-KOS-46 bitmemiş kodu, ruff 2 E501 kalip.py); test_bekci + test_kasa_temiz yazar adı K-0124 dosya adında (YAY-HER-1n)]] · sıra 3
- ~~[[Plan yürütücü 2 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (2. parça)]]~~
- ~~[[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (3. parça)]]~~
- ~~[[Plan yürütücü 4 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (4. parça)]]~~
- ~~[[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (5. parça)]]~~
- ~~[[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (6. parça)]]~~
- ~~[[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (7. parça)]]~~
- -- **[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (8. parça)]]**
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-38|38 yh-kos: biten her maddeye kısa düz açıklama (işçi çıkışı, kos durum, gece raporu)]]~~
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-39|39 Canlı adım notu: sürücü alt ajanın her aracını _durum/CANLI.md'ye yazar (Obsidian), panel hapı adım sayısı + son adım]]~~
  - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-40|40 kos, kişi maddesinin son cevabı olumsuzsa (Düzende sorun var) eski Şimdi yap onayıyla maddeyi yeniden almasın]] · sıra 85
  - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41|41 İkinci ajan: canlı koşu sürerken kişinin verdiği iş]] · sıra 86
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41a|41a yh ikinci KOD [--onay]: canlı maddeye karşı çakışma raporu (aynı madde, üst/alt, alan, dosya, dependsOn); red, UYARI ya da onaylıysa bu oturumda basla (test)]] · sıra 86
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41b|41b Kos kancası: /yh-ikinci istemi ve ikinci işin sahibi oturumun istemleri dur isteği yazmaz (test)]] · sıra 87
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41c|41c Canlı koşu sürerken ikinci sohbette ID'siz basla / sonraki reddi; sürücü sec ikinci işi ve çakışanı geçer (test)]] · sıra 88
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41d|41d /yh-ikinci komutu, reference/kos.md ve TASARIM ilgili bölüm]] · sıra 89
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41e|41e Metro haritada seçili madde için Ajan başlat düğmesi: denetim, red / uyarı panelde, terminale claude "/yh-ikinci KOD" (kokpit testi)]] · sıra 90
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-42|42 Bölme sonrası çift kaydet sahte '2 deneme kapanmadı' sorunu açıyor: bolundu sonrası kaydet deneme sayılmaz, kaydı yalnız sürücü yapar]]~~
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-43|43 Teşhis turu: 2. başarısızlıkta DUR yerine teşhis paketi; neden sınıfı (kapı, bağımlılık, büyük, dış, hata) ve sınıfa göre bagla / bol / dis / çözüm maddesi]]~~
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-44|44 Her engelin çözüm yolu: çözümsüz açık sorun durum ve devirde görünür; çözüm üret paketi deneme özetleri, değişen dosyalar, test satırı, benzer kapalı sorun dersleriyle zenginleşir]]~~
  - ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-45|45 Sorun gürültüsü: kapı onay soruları sorun sayısına girmez (ayrı tür ya da yalnız [?]); kalıp anahtarı teşhis sınıfını taşır]]~~
  - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48|48 Koşu sonu özeti tek kaynak]] · sıra 91
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48a|48a Özet verisi: commit'lenmemiş dosyalar madde başına ve sahipsiz; koşuda açılan sorun, ret, commit hatası, soru]] · sıra 91
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48b|48b Gece raporuna iki bölüm: Commit'lenmemiş değişiklikler ve Yolda çıkanlar, her birinde ne yapmalı satırı]] · sıra 92
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48c|48c Durum çıktısı, gündüz ve gece komut sonu ve devir kartı bu bölümleri verir]] · sıra 93
  - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49|49 Kokpitte koşu sonu paneli]] · sıra 22
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49a|49a Pano verisine koşu sonu alanı ve kokpitte Koşu sonu paneli; satır tıkı notu açar]] · sıra 22
    - ★ [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49b|49b Testler: rapor bölümleri, durum çıktısı, panel aynı satırları gösterir]] · sıra 30
  - -- [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50|50 Kayıp: 22:25'te çalışma ağacı 19:45 stash hâline döndü; 19:45–22:25 commit'lenmemiş iş (Durdur düğmesi kodu, MOT-KOS-41…45, F-0022/23/24 maddeleri, olaylar) silindi; kurtarma ve önleme]] · sıra 94
    - ⛔ [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50a|50a Kurtarma: kayıp 22:24 hâli ve 22:25 sonrası üç yollu birleştirildi, yedek ref'ler, tek commit]] · sıra — · S-0038
    - ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50b|50b Önleme: işçi oturumunda git stash, checkout --, restore, reset --hard, clean reddedilir; önceden var olan test hatası için geçici worktree]]~~
    - ★ [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50c|50c Kalan stash@{0} (19:45) ve yedek ref'lerin akıbeti: MOT-BAS-28/29 kodu taşınınca temizlenir]] · sıra 94
    - ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50d|50d Önceki iz: işçi maddeyi almadan motor ucuzca bakar (eski bitti olayı, commit mesajında kod, kodda kod adı); iz varsa paket önce doğrula der, yeniden yazdırmaz]]~~
    - ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-50e|50e Oto commit: her biten maddede (koşu ve elle) maddenin dosyaları açık dala commit; sahipsiz girmez; push yok; ayarla kapatılır]]~~
- -- **[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (9. parça)]]**
  - ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-46|46 Ders döngüsü: çözüm maddesi taslak dersi doldurur, ders bağlanmadan engel kapanmaz; tekrar eden sınıf paket kuralı ya da kapı önerisine döner]]~~
  - ★ [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-47|47 yh sorunlar --ozet: tür ve sınıf dağılımı, açık kalma süresi, yanlış alarm ve dersli kapanış oranı; panelde şerit]] · sıra 31
  - -- [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52|52 Canlı madde ara kaydı: yeni oturum sohbeti okumadan sürer, madde bitince silinir]] · sıra 10
    - ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52a|52a Motor: yh ara KOD "yapılan" [--sirada], _durum/ara/<id>.md madde başına, boyut sınırı; bitti ve TAMAM kaydet siler (test)]]~~
    - ★ [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52b|52b Mekanik doldurma: Stop kancası ve sürücü değişen dosya, son test satırı, son adımları kayda yazar; model token harcamaz (test)]] · sıra 10
    - ★ [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52c|52c Paket ve sözleşme: paket ara kayıt satırlarını taşır; reference/kos.md ve işçi istemi anlamlı adımda yh ara der (test)]] · sıra 11
- ~~[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde|Sinir ağı]]~~
- -- **[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu]]**
  - ~~[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-1|1 yh-sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala; mekanik düzelt, anlamı kişiye sor (F-0009)]]~~
  - ★ [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-2|2 Sorgu paketi bayat bulgu taşımasın: kanıt dosyası artık yoksa eski kayıt pakete girmez (ya da yeni yola bağlanır)]] · sıra 95
  - ★ [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-3|3 Sorgu cevabından açılan karar adı bozulmasın: özetteki K-xxxx / madde kimliği silinip 'in '…' gibi kırık ad çıkmasın]] · sıra 96
- ~~[[Çekirdek — motorun çekirdeği|Çekirdek]]~~
- -- **[[Çekirdek 2 — motorun çekirdeği|Çekirdek (2. parça)]]**
  - ~~[[Çekirdek 2 — motorun çekirdeği#^mot-cek-12|12 yh cevap: 'bekle' / 'hayır' cevabı maddeyi açmasın; [?] kalsın ya da engel sorunu açsın]]~~
  - ~~[[Çekirdek 2 — motorun çekirdeği#^mot-cek-13|13 İstek I-0001: hata MOT-CEK-12 için çözüm üret]]~~
  - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14|14 Son evre kapısı]] · sıra 12
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14a|14a Evre ayarı: kategori tablosunda evre, alan ön bilgisi evre, madde evre alanı; geçersiz değeri yh dogrula uyarır]] · sıra 13
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14b|14b sira.son_kapisi, plan_kapisi içinde: son evre maddesi son dışı açık yaprak varken bekler; onay kişi ve evre_acildi olayı geçirir]] · sıra 12
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14c|14c yh evre ac / kapat EVRE + neden_bekliyor ve devir kartı metni]] · sıra 14
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14d|14d Bu depoda Yayın kategorisi evre = son; Roadmap ve panoda son evre etiketi]] · sıra 15
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-14e|14e Testler: kapı, açma yolları, proje bitince kendiliğinden girme]] · sıra 16
  - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15|15 Evre sırası]] · sıra 17
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15a|15a Evre değerleri ve surekli bayrağı; ayar okuma, yh dogrula]] · sıra 17
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15b|15b sira.anahtar içine evre sırası: P0 / P1 ve öne alınanlardan sonra, kritik yoldan önce; evresiz = çekirdek]] · sıra 18
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15c|15c sablonlar/yazilim/sablon.toml: kategori evreleri + evre_profil tablosu (mobil, web, cli, kütüphane, oyun)]] · sıra 19
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15d|15d yh hat dallar ekle --sablon ve dallar sor evreyi taşır; dallar uygula ayara yazar]] · sıra 20
    - ★ [[Çekirdek 2 — motorun çekirdeği#^mot-cek-15e|15e yh yarim sira katman içinde evre kullanır; testler]] · sıra 21

### Eklenti

- ~~[[Eklenti ve kurulum — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum]]~~
- -- **[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır|Eklenti ve kurulum (2. parça)]]**
  - ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-5|5 Kurulum güncel tutar: depoda olmayan komut ve skill kaldırılır, eski sürüm sorularak güncellenir]]~~
  - -- [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6|6 Araç envanteri: proje, kullanıcı ve eklenti skill / komut / kanca / MCP / eklenti listesi, salt okuma (yh arac)]] · sıra 97
    - ★ [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6a|6a Ölçüm: son 30 gün oturum kaydından kanca başına bayt, MCP sunucusu başına çağrı, skill çağrısı; token tahmini (test)]] · sıra 97
    - ★ [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6b|6b Uygunluk: amaç kararı ve proje yapısıyla eşleştirme; kullanılmayan ve uzak = kapat adayı, belirsiz = koru (test)]] · sıra 98
    - ★ [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6c|6c Ekleme önerisi: yh hat skill adayları ve yapıya uygun skill / MCP; ağ izinliyse arama; kurulum kişiye (test)]] · sıra 99
    - ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6d|6d Uygula: tek soru turu, onayla proje .claude/settings.json'a yazar, yedek ve geri alma; kullanıcı düzeyi yalnız öneri (test)]]~~
    - ★ [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6e|6e Bağlantı: yarım zincirde sorgudan sonra, yeni projede skill aşaması araç aşamasına genişler, saglik hatırlatır (test)]] · sıra 100
    - ★ [[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır#^ekl-kur-6f|6f Uçtan uca: örnek kasada sahte kayıtlarla ölçüm, öneri, yazım ve geri alma (test)]] · sıra 101

### Yayın

- -- **[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + ikinci projede "projeme kur" ile]] · sıra 1
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]]~~
    - ▶ **[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]]** · sıra 1
    - -- [[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n|1n Repo açılınca plugin.json repository / homepage / author, marketplace owner ve README <repo-url> doldurulur; görünen ad için gizlilik istisnası]] · sıra —
      - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n-1|1n-1 Eklenti bilgisine gerçek repo adresi ve yazar adı yazılır]]~~
      - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n-2|1n-2 README ve README.en içindeki <repo-url> gerçek adresle değiştirilir]]~~
      - ❓ [[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n-3|1n-3 Gizlilik taraması doldurulan ad ve adresle 0 bulgu verir]]
  - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-9|9 Çözüm: test_kur 3 testi alt ajan kabuğunda stdout None ile kırılıyor (PowerShell'de 6/6)]]~~
- ~~[[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (3. parça)]]~~
- ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (4. parça)]]~~

<!-- /yh:roadmap -->
