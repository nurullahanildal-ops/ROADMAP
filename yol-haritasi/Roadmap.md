# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%95 bitti** (1217 / 1280) · FAZ %62 · bitiş ~1 gün

**Kilometre taşları:** ~~FAZ 0 Keşif ve ana plan~~ · ~~FAZ 1 Ortak Git altyapısı~~ · ~~FAZ 2 Laptop katılım kapısı~~ · ~~FAZ 3 Ortak sözleşmeler ve çekirdek~~ · FAZ 6 C diski ve fiziksel düzen %62 · FAZ 4 Ortak beyin ve beceriler %0 · ~~FAZ 7 Profesyonel kokpit~~ · FAZ 5 Bilgi indeksi ve token %0 · FAZ 6-C Eski kaynak temizliği %0 · FAZ 8 VAREZ tam entegrasyon %0 · ~~v0.1 Özel yetenek reposu~~ · FAZ 9 Ortak doğrulama ve teslim %0 · ~~v1.0 Açık sürüm~~

▶ **Şimdi:** [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-16|EKO-DSK-16 Çözüm: Doublepc geçişi dizüstünde kayıt bekliyor]] · Ekosistem › FAZ 6 C diski ve fiziksel düzen › 16
**Sıradaki:** 2. [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-13|EKO-DSK-13]] · 3. [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-15|EKO-DSK-15]] · 4. [[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-47|EKO-KSF-47]]
**Açık sorunlar (3):** [[S-0190 Ajan terminal çıktısı nabızla herkese açık depoya|S-0190]] · [[S-0191 Doublepc geçişi dizüstünde kayıt bekliyor|S-0191]] · [[S-0203 Karantina silmesi 2026-12-17 tarihini bekliyor|S-0203]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~2 gün · güven orta (1078 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Ekosistem %76"]
  P --> K1["Motor %99"]
  P --> K2["Eklenti %100"]
  P --> K3["Yayın · son evre %100"]
  M0(["FAZ 0 Keşif ve ana plan ✓"])
  M1(["FAZ 1 Ortak Git altyapısı ✓"])
  M0 --> M1
  M2(["FAZ 2 Laptop katılım kapısı ✓"])
  M1 --> M2
  M3(["FAZ 3 Ortak sözleşmeler ve çekirdek ✓"])
  M2 --> M3
  M4(["FAZ 6 C diski ve fiziksel düzen"])
  M3 --> M4
  M5(["FAZ 4 Ortak beyin ve beceriler"])
  M4 --> M5
  M6(["FAZ 7 Profesyonel kokpit ✓"])
  M5 --> M6
  M7(["FAZ 5 Bilgi indeksi ve token"])
  M6 --> M7
  M8(["FAZ 6-C Eski kaynak temizliği"])
  M7 --> M8
  M9(["FAZ 8 VAREZ tam entegrasyon"])
  M8 --> M9
  M10(["v0.1 Özel yetenek reposu ✓"])
  M9 --> M10
  M11(["FAZ 9 Ortak doğrulama ve teslim"])
  M10 --> M11
  M12(["v1.0 Açık sürüm ✓"])
  M11 --> M12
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

### Ekosistem

- ~~[[FAZ 0 Keşif ve ana plan — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan]]~~
- ~~[[FAZ 0 Keşif ve ana plan 2 — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan (2. parça)]]~~
- ~~[[FAZ 0 Keşif ve ana plan 3 — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan (3. parça)]]~~
- ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan (4. parça)]]~~
- -- **[[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan (5. parça)]]**
  - ~~[[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-43|43 Önlem: Masaüstü işi laptopa gitti, masaüstü saatlerce madde almadı]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-44|44 Önlem: Bitmiş faza madde eklemek faz kapısını yeniden kilitler]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-45|45 Önlem: Depo daha uzun yola taşınınca uzun ref okunamaz (git log eşit değil)]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-46|46 Önlem: Koşu sürerken laptop dalı sınamak masaüstünü işsiz bırakır]]~~
  - ★ [[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-47|47 Önlem: Klasör ad değiştirme WinError 5: Gezgin izleme tanıtıcısı]] · sıra 4
  - ★ [[FAZ 0 Keşif ve ana plan 5 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-48|48 Önlem: VAREZ taşınınca sürüm kapısı düşer]] · sıra 5
- ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (2. parça)]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (3. parça)]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 4 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (4. parça)]]~~
- ~~[[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır|FAZ 2 Laptop katılım kapısı]]~~
- ~~[[FAZ 2 Laptop katılım kapısı 2 — Laptop ortak depo ve görev ağacına bağlanır|FAZ 2 Laptop katılım kapısı (2. parça)]]~~
- ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek]]~~
- ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça)]]~~
- ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır|FAZ 3 Ortak sözleşmeler ve çekirdek (3. parça)]]~~
- ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 4 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek (4. parça)]]~~
- **[[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri|FAZ 4 Ortak beyin ve beceriler]]**
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1|1 Beyin modeli]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1a|1a Genel beyin]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1b|1b Proje beyni şablonu ve denetim]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-1c|1c Proje beyinlerini güncelle]] · sıra —
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2|2 Skills / MCP / Hooks kataloğu]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2a|2a Envanter]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2b|2b Yineleme]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-2c|2c Ajan → beceri eşlemesi]] · sıra —
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-3|3 Hafıza ve ders kapsamı]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-3a|3a Kapsam genişler]] · sıra —
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-4|4 Hooks merkezi]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-4a|4a Olay-hook eşlemesi]] · sıra —
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5|5 Yetenek kaydı]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5a|5a Yetenek şeması]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-5b|5b Yetenek arama]] · sıra —
  - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6|6 Yayın kapısı]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6a|6a Yayımla komutu]] · sıra —
    - ★ [[FAZ 4 Ortak beyin ve beceriler — Genel ve proje beyinleri, Skills MCP Hooks merkezi envanteri#^eko-byn-6b|6b Hazır olmayan çağrılmaz]] · sıra —
- **[[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü|FAZ 5 Bilgi indeksi ve token]]**
  - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1|1 Taban ölçüm]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1a|1a Okuma ölçümü]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-1b|1b Taban]] · sıra —
  - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2|2 Metadata / hash indeksi]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2a|2a İlk indeks]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2b|2b Artımlı]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2c|2c Modül ve import haritası]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-2d|2d Sembol indeksi]] · sıra —
  - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3|3 Katmanlı bağlam]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3a|3a 0–4 katman]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-3b|3b Hata bağlamı]] · sıra —
  - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-4|4 Büyük ağaç ve uç durum testleri]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-4a|4a 100k dosya]] · sıra —
  - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-5|5 Tasarruf karşılaştırması]] · sıra —
    - ★ [[FAZ 5 Bilgi indeksi ve token — Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü#^eko-idx-5a|5a Gerçek karşılaştırma]] · sıra —
- -- **[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir|FAZ 6 C diski ve fiziksel düzen]]**
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1|1 Manifest motoru]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-2|2 Çalışma merkezi iskeleti]]~~
  - -- [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3|3 Onaylı taşıma dalgaları]] · sıra —
    - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3a|3a Mutlak yol etkisi]]~~
    - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3b|3b Dalga 1 küçük depolar]]~~
    - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3c|3c Dalga 2 Varez Şirket → 01-VAREZ-MOTORU]]~~
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3d|3d Dalga 3 ROADMAP → 00-YOL-HARITASI\ROADMAP]] · sıra —
    - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3e|3e Ortak varlıklar ve referanslar]]~~
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4|4 Eski kaynak]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4a|4a Onaylı temizlik listesi]] · sıra —
  - -- [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5|5 Harita geçişi]] · sıra —
    - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5a|5a Geçiş planı]]~~
    - ⛔ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5b|5b Onaylı geçiş]] · sıra — · S-0181
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-6|6 Gerçek envanter]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-7|7 Silme güvencesi]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-10|10 Çözüm: Skill önerisi: «eko-dsk» iş türü tekrarlıyor]]~~
  - ▶ **[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-16|16 Çözüm: Doublepc geçişi dizüstünde kayıt bekliyor]]** · sıra 1
  - ~~[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-25|25 Çözüm: yh kos teşhis (hata): kişinin "elle oturuma izin veriyorum" cevabını motor elle oturum diye tanımıyor, madde ağsız alt a]]~~
- -- **[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir|FAZ 6 C diski ve fiziksel düzen (2. parça)]]**
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-8|8 Claude kalıntıları]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-9|9 Yeni proje yeri]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-11|11 Geçiş planı komuta bağlansın (yh proje gec --kuru)]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-12|12 Birleştir: GTA 5 FİVEM CLOTHİNG FiveM-Dev içine (B4)]]~~
  - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-13|13 Birleştir: ETERNALCOM içeriği VarezEternalcom'a (B1)]] · sıra 2
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-14|14 Birleştir: iki yerel LLM sunucusu tek servis klasöründe (B2)]]~~
  - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-15|15 Doublepc origin uzak adresi Gitea'ya (B5)]] · sıra 3
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-17|17 Dalga 2: kısayollu ve kirli depolar (3b-2)]]~~
  - ⛔ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-18|18 Karantina 7 gün sonra kişi onayıyla silinir (2026-12-17)]] · sıra — · S-0203
  - ~~[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-19|19 VAREZ günlük yedeğine döndürme kuralı ve yedek yeri]]~~
- -- **[[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir|FAZ 6 C diski ve fiziksel düzen (3. parça)]]**
  - ~~[[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-20|20 Yedeksiz depoları Gitea'ya it ve git bundle yedeği al]]~~
  - ~~[[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-21|21 Taşıma yedeği kopyalarını sil, manifestler kalsın (19 GB)]]~~
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-22|22 FAZ 6 kapanış denetimi: geri alma denemesi, eski yol taraması]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-23|23 Gitea'da LFS sunucusunu aç, FiveM-Dev LFS nesnelerini it]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-24|24 İnceleme kopyasını (REVIEW-EXPORT) 90-YEDEKLER altına taşı]] · sıra 7
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-26|26 Masaüstü kısayolları eski proje yollarını gösteriyor (Atölye, Voice Control)]] · sıra 6
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-27|27 VAREZ yerel commit'lerini uzak depoya it (219 commit)]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-28|28 C kökü artıklarını karantinaya al ve sil (sınıflama sonrası)]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-29|29 VarezSecrets güvenlik kontrolü: erişim izni ve OneDrive eşitlemesi]] · sıra —
- ~~[[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit]]~~
- -- **[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit (2. parça)]]**
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-10|10 Bilgisayarlar paneline bu makinenin ölçümü ve Git ileri / geri sayısı]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-12|12 Ekran testi: yol haritası ilk ekranda değil]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-13|13 Dosya Merkezi: uzak dosya makine etiketiyle]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-14|14 Yeni altı sekme panel yerleşiminde sekme olarak gruplansın, yükseklik yetsin]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-15|15 Çıktı kartında katalog yolunu proje ayarına yaz]]~~
  - -- [[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-17|17 Canlı koşu panelinde ajanların son terminal çıktısı (gizli değerler maskeli)]] · sıra —
    - ~~[[FAZ 7 Profesyonel kokpit 3 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-17a|17a Gizli değer maskesi ve ajan özetinde son N satır (motor)]]~~
    - ~~[[FAZ 7 Profesyonel kokpit 3 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-17b|17b Ajan araç sonucunun metnini son N satır halkası olarak kayda yaz]]~~
    - ~~[[FAZ 7 Profesyonel kokpit 3 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-17c|17c Canlı koşu panelinde ajanın son terminal çıktısı kutusu]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-18|18 Her iş için başlangıç SHA ve bitiş SHA takibi]]~~
  - ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-19|19 Yeni Git dalı açılma olaylarının kaydı ve panelde gösterimi]]~~
- ~~[[FAZ 7 Profesyonel kokpit 3 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit (3. parça)]]~~
- **[[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme|FAZ 8 VAREZ tam entegrasyon]]**
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-1|1 VAREZ haritasına devret]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-1a|1a Motor fikirleri]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-2|2 Kaynak adaptörü]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-2a|2a Arbiter okuma]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3|3 Model kataloğu]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3a|3a Tarayıcı]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-3b|3b Katalog ve yineleme]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-4|4 Kaynak tabanlı yönlendirme]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-4a|4a Dağıtım]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-5|5 Jarvis köprüsü]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-5a|5a Jarvis → yh]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-6|6 Çapraz proje sorun yürütme]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-6a|6a Tek sorun, bağlı doğrulama]] · sıra —
  - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7|7 Orkestrasyon köprüsü]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7a|7a Durum ucu JSON]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7b|7b Üst iş DAG'ı]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7c|7c Proje yönlendirici]] · sıra —
    - ★ [[FAZ 8 VAREZ tam entegrasyon — Arbiter, model kataloğu, kaynak tabanlı yönlendirme#^eko-vrz-7d|7d Senaryo testleri]] · sıra —
- **[[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır|FAZ 9 Ortak doğrulama ve teslim]]**
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-1|1 Git ve ekip]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-1a|1a Gerçek iki makine]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-2|2 Ekosistem]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-2a|2a Proje geçişi, hata etkisi, yinelenmezlik, model ve kaynak]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-3|3 Kokpit gözle]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-3a|3a Kişi kontrolü]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-4|4 Bilgi ve token]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-4a|4a Ölçüm raporu]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5|5 Dosya sistemi ve yedek]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5a|5a C diski denetimi]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5b|5b Yedekten geri yükleme]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-6|6 Teslim]] · sıra —
    - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-6a|6a Teslim raporu ve ekleme rehberi]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-7|7 Teslimde genel yalniz satırı silinince koşunun hangi alanları alacağını sına]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-8|8 Genel kullanıcı yolu denemesi: eko kapalıyken temiz kurulum]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-9|9 Sorgu düzeltmesi maddesinin başlığı alıntı ya da parantez ortasında kesilmesin]] · sıra —

### Motor

- ~~[[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (1. parça)]]~~
- ~~[[Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (2. parça)]]~~
- ~~[[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (3. parça)]]~~
- ~~[[Başlangıç hattı 4 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (4. parça)]]~~
- ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (5. parça)]]~~
- ~~[[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (6. parça)]]~~
- ~~[[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (7. parça)]]~~
- ~~[[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (8. parça)]]~~
- ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (9. parça)]]~~
- ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (10. parça)]]~~
- ~~[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (11. parça)]]~~
- ~~[[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (12. parça)]]~~
- ~~[[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (13. parça)]]~~
- ~~[[Başlangıç hattı 14 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (14. parça)]]~~
- ~~[[Başlangıç hattı 15 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (15. parça)]]~~
- ~~[[Başlangıç hattı 16 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (16. parça)]]~~
- ~~[[Başlangıç hattı 17 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (17. parça)]]~~
- ~~[[Başlangıç hattı 18 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (18. parça)]]~~
- ~~[[Başlangıç hattı 19 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (19. parça)]]~~
- ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (20. parça)]]~~
- ~~[[Başlangıç hattı 21 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (21. parça)]]~~
- ~~[[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir]]~~
- ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni|Beyin ve devir (2. parça)]]~~
- ~~[[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir (3. parça)]]~~
- ~~[[Beyin ve devir 4 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir (4. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm — projeyi baştan sona görmek|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (3. parça)]]~~
- ~~[[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi]]~~
- ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi (2. parça)]]~~
- ~~[[Devralma metodolojisi 3 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi (3. parça)]]~~
- ~~[[Düzen — her madde yerli yerinde|Düzen — her madde yerli yerinde]]~~
- ~~[[Düzen 2|Düzen — her madde yerli yerinde (2. parça)]]~~
- ~~[[Ekip kipi — her makine bağımsız geliştirici|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici]]~~
- ~~[[Ekip kipi 2 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (2. parça)]]~~
- ~~[[Ekip kipi 3 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (3. parça)]]~~
- ~~[[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita]]~~
- ~~[[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (2. parça)]]~~
- ~~[[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (3. parça)]]~~
- ~~[[Harita 4 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (4. parça)]]~~
- ~~[[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (5. parça)]]~~
- ~~[[Harita 6 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (6. parça)]]~~
- ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (7. parça)]]~~
- ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (8. parça)]]~~
- ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (9. parça)]]~~
- ~~[[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (10. parça)]]~~
- ~~[[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (11. parça)]]~~
- ~~[[Harita 12 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (12. parça)]]~~
- ~~[[Harita 13 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (13. parça)]]~~
- ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (1. parça)]]~~
- ~~[[Plan yürütücü 2 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (2. parça)]]~~
- ~~[[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (3. parça)]]~~
- ~~[[Plan yürütücü 4 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (4. parça)]]~~
- ~~[[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (5. parça)]]~~
- ~~[[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (6. parça)]]~~
- ~~[[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (7. parça)]]~~
- ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (8. parça)]]~~
- ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (9. parça)]]~~
- ~~[[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (10. parça)]]~~
- ~~[[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (11. parça)]]~~
- ~~[[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (12. parça)]]~~
- ~~[[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (13. parça)]]~~
- ~~[[Plan yürütücü 14 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (14. parça)]]~~
- ~~[[Plan yürütücü 15 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (15. parça)]]~~
- ~~[[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (16. parça)]]~~
- ~~[[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (17. parça)]]~~
- ~~[[Plan yürütücü 18 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (18. parça)]]~~
- ~~[[Plan yürütücü 19 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (19. parça)]]~~
- ~~[[Plan yürütücü 20 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (20. parça)]]~~
- ~~[[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (21. parça)]]~~
- ~~[[Plan yürütücü 22 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (22. parça)]]~~
- ~~[[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (23. parça)]]~~
- ~~[[Plan yürütücü 24 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (24. parça)]]~~
- ~~[[Plan yürütücü 25 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (25. parça)]]~~
- ~~[[Plan yürütücü 26 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (26. parça)]]~~
- ~~[[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (27. parça)]]~~
- ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (28. parça)]]~~
- -- **[[Plan yürütücü 29 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (29. parça)]]**
  - ~~[[Plan yürütücü 29 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-140|140 Elle yh bitti commit'i de sınama kuyruğuna girsin]]~~
  - ~~[[Plan yürütücü 29 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-141|141 Sürücü SHA testinde kodlama belirtimi eksik]]~~
  - ~~[[Plan yürütücü 29 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-142|142 Vekil makine / sahiplik sorularını kritik say, cevaplamasın]]~~
  - ★ [[Plan yürütücü 29 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-143|143 Panel cevabı 'elle oturuma izin veriyorum' olan madde işçiye değil ana oturuma gitsin]] · sıra 8
- ~~[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde|Sinir ağı]]~~
- ~~[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu]]~~
- ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (2. parça)]]~~
- ~~[[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (3. parça)]]~~
- -- **[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (4. parça)]]**
  - ~~[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-20|20 Teşhis bulgusu sorgula kaydına girsin: teshis merceği süzgeçte, kanıt olaylar.jsonl satırı; teşhis özeti satır numarası versin, test_yh_soru_uctan_uca expectedFailure kalksın]]~~
  - ~~[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-22|22 /yh-soru talimatı motorla uyuşmuyor: süzgeç düğümsüz teşhis sorusunu reddediyor, bulgu 'baslik' değil 'ozet' istiyor]]~~
  - ~~[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-23|23 Sorgu taraması şablon sorularında kimliği farklı kararları çelişki saymasın; düzen kaydı kaynağı kisi olmasın]]~~
  - ~~[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-24|24 Sorgu düzeltmesi: Paketteki tek YÜKSEK motor bulgusu yanlış alarm. K-0409 ile K-0411 birbiriyle çe]]~~
  - ★ [[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-25|25 Karar dosya adında anılan karar / madde kimlikleri düşmesin]] · sıra 9
- **[[Sorgu 5 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (5. parça)]]**
  - ★ [[Sorgu 5 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-26|26 Sorgu kapanış engeli: düzeltme alıntılanan satırın dışındaysa madde kapanamıyor]] · sıra 10
- ~~[[Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı]]~~
- ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (2. parça)]]~~
- ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (3. parça)]]~~
- ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (4. parça)]]~~
- **[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (5. parça)]]**
- ~~[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça)]]~~
- ~~[[Verim ve güvence 7 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (7. parça)]]~~
- ~~[[Çekirdek — motorun çekirdeği|Çekirdek]]~~
- ~~[[Çekirdek 2 — motorun çekirdeği|Çekirdek (2. parça)]]~~
- ~~[[Çekirdek 3 — motorun çekirdeği|Çekirdek (3. parça)]]~~
- ~~[[Çok proje|Çok proje]]~~
- ~~[[Çok proje 2|Çok proje (2. parça)]]~~

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum]]~~
- ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır|Eklenti ve kurulum (2. parça)]]~~
- ~~[[Eklenti ve kurulum 3 — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum (3. parça)]]~~

### ~~Yayın (son evre)~~

- -- **[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + ikinci projede "projeme kur" ile]] · sıra —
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
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]]~~
    - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n|1n Repo açılınca plugin.json repository / homepage / author, marketplace owner ve README <repo-url> doldurulur; görünen ad için gizlilik istisnası]]~~
  - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-9|9 Çözüm: test_kur 3 testi alt ajan kabuğunda stdout None ile kırılıyor (PowerShell'de 6/6)]]~~
- ~~[[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (3. parça)]]~~
- ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (4. parça)]]~~
- ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (5. parça)]]~~
- ~~[[Herkese açık sürüm 6 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (6. parça)]]~~

<!-- /yh:roadmap -->

<!-- yh:motorlar -->
## Motorlar

Salt okunur; maddeler her motorun kendi haritasında. Değiştirmek için: `yh --kok <motor> …`.

- **Doublepc** · %44 (52 / 116) · yarım yok · sıradaki ALT-ENGEL-1b Katalog + çağırıcı + ilk eylemler (ses köprüsü kuralı K-0061 · 0 soru · [harita](<file:///C:/Projeler/Doublepc/yol-haritasi/Roadmap.md>)
<!-- /yh:motorlar -->
