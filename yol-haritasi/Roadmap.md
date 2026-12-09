# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%92 bitti** (1140 / 1229) · FAZ %93 · bitiş ~2 gün

**Kilometre taşları:** FAZ 0 Keşif ve ana plan %93 · ~~FAZ 1 Ortak Git altyapısı~~ · ~~FAZ 2 Laptop katılım kapısı~~ · FAZ 3 Ortak sözleşmeler ve çekirdek %46 · FAZ 6 C diski ve fiziksel düzen %0 · FAZ 4 Ortak beyin ve beceriler %0 · ~~FAZ 7 Profesyonel kokpit~~ · FAZ 5 Bilgi indeksi ve token %0 · FAZ 6-C Eski kaynak temizliği %0 · FAZ 8 VAREZ tam entegrasyon %0 · ~~v0.1 Özel yetenek reposu~~ · FAZ 9 Ortak doğrulama ve teslim %0 · ~~v1.0 Açık sürüm~~

▶ **Şimdi:** [[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-24|MOT-EKP-24 Çözüm: Bölünmüş üst madde sahipliği alan kilidini tutuyor]] · Motor › Ekip kipi — her makine GitHub klonundan bağımsız geliştirici › 24
**Sıradaki:** 2. [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-40|EKO-KSF-40]] · 3. [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-41|EKO-KSF-41]] · 4. [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-42|EKO-KSF-42]]
**Açık sorunlar (2):** [[S-0150 Skill önerisi «eko-ckr» iş türü tekrarlıyor|S-0150]] · [[S-0167 Bölünmüş üst madde sahipliği alan kilidini tutuyor|S-0167]]
**Bitiş:** en iyi ~1 gün · olası ~2 gün · kötü ~2 gün · güven orta (1071 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Ekosistem %61"]
  P --> K1["Motor %99"]
  P --> K2["Eklenti %100"]
  P --> K3["Yayın · son evre %100"]
  M0(["FAZ 0 Keşif ve ana plan"])
  M1(["FAZ 1 Ortak Git altyapısı ✓"])
  M0 --> M1
  M2(["FAZ 2 Laptop katılım kapısı ✓"])
  M1 --> M2
  M3(["FAZ 3 Ortak sözleşmeler ve çekirdek"])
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
- -- **[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir|FAZ 0 Keşif ve ana plan (4. parça)]]**
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-31|31 Önlem: Eklenti testinde kendiliğinden komut gerçek yh komutunu koşar]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-32|32 Önlem: Sahte uzak makine gerçek süzgeçten gevşek olunca hata testte görünmez]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-33|33 Önlem: Test klonunda git kimliği yok: CI'da birleştirme commit'i düşer]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-34|34 Önlem: Dal birleşmedi engeli: yama ana dalda eşdeğerse sahte]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-35|35 Önlem: Canlı depoda sınama: eşitlik değil ileri gidiş denetlenir]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-36|36 Önlem: Öteki projede yapılan denemenin sayımı o projenin günlüğünden, o makinede yapılır]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-37|37 Önlem: Son evre maddesi [/] kalınca iki makinenin koşusu kilitlenir]]~~
  - ~~[[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-38|38 Önlem: Token tasarrufu iki düzeyde ölçülür: araç çıktısı ve oturum toplamı]]~~
  - ★ [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-40|40 Önlem: Skill talimatı paket sözleşmesini tekrarlamamalı, çelişmemeli]] · sıra 2
  - ★ [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-41|41 Önlem: Boş test seçimi geçti sayılmaz]] · sıra 3
  - ★ [[FAZ 0 Keşif ve ana plan 4 — C diski ve projeler yalnız metadata ile envanterlenir#^eko-ksf-42|42 Önlem: Etkilenen test seçimi depo çapı bekçi testlerini atlar]] · sıra 4
- ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (2. parça)]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (3. parça)]]~~
- ~~[[FAZ 1 Ortak Git altyapısı 4 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (4. parça)]]~~
- ~~[[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır|FAZ 2 Laptop katılım kapısı]]~~
- ~~[[FAZ 2 Laptop katılım kapısı 2 — Laptop ortak depo ve görev ağacına bağlanır|FAZ 2 Laptop katılım kapısı (2. parça)]]~~
- -- **[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek]]**
  - -- [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1|1 Katalog çekirdeği]] · sıra —
    - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1a|1a Sürümlü şema]]~~
    - -- [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b|1b Proje kaydı]] · sıra —
      - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b-1|1b-1 Proje kaydını okuma]]~~
      - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b-2|1b-2 Proje kaydı yazma]]~~
      - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b-3|1b-3 Proje kaydı komutu (yh eko proje)]] · sıra —
    - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1c|1c Makine kaydı]]~~
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1d|1d Modül yalıtımı]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2|2 Grafik veri modeli]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2a|2a Düğüm ve kenar]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2b|2b Etki sorgusu]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3|3 Koordinatör sözleşmesi]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3a|3a Görev dağıtım kuralı]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3b|3b Proje geçiş kartı]] · sıra —
  - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4|4 Kokpit modül iskeleti]]~~
  - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-5|5 Windows uyumluluk]]~~
  - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6|6 Harita ROADMAP'te: kod kökü ile harita kökü ayrılır]]~~
  - -- [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7|7 yh-kur kaydol akışı]] · sıra —
    - ~~[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7a|7a `yh proje kaydol <yol>`]]~~
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7b|7b yh-kur skill'i kaydola döner]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7c|7c Eski düzen uyarısı]] · sıra —
  - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-8|8 Çözüm: Skill önerisi: «eko-ckr» iş türü tekrarlıyor]] · sıra —
- **[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça)]]**
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-9|9 Sorgu düzeltmesi: Ayarlar görünümündeki 'Koşunun aldığı dallar' satırı yalnız global `[kos] yalniz]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10|10 Proje hiyerarşisi]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10a|10a Şema bicim 2]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-10b|10b Sınıflama ölçütü]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11|11 Şirket haritası]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11a|11a Şirket haritası iskeleti]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-11b|11b İlerleme toplama]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-12|12 Motor kaydı]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır#^eko-ckr-12a|12a Görünen adlar]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır#^eko-ckr-12b|12b Motor projeleri kaydı]] · sıra —
- **[[FAZ 3 Ortak sözleşmeler ve çekirdek 3 — harita kökü kod kökünden ayrılır|FAZ 3 Ortak sözleşmeler ve çekirdek (3. parça)]]**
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
- **[[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir|FAZ 6 C diski ve fiziksel düzen]]**
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1|1 Manifest motoru]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1a|1a Manifest]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1b|1b Doğrula-kopyala-karşılaştır]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-1c|1c Junction / symlink kapısı]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-2|2 Çalışma merkezi iskeleti]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-2a|2a C:\VAREZ-SIRKET\]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3|3 Onaylı taşıma dalgaları]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3a|3a Mutlak yol etkisi]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3b|3b Dalga 1 küçük depolar]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3c|3c Dalga 2 Varez Şirket → 01-VAREZ-MOTORU]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3d|3d Dalga 3 ROADMAP → 00-YOL-HARITASI\ROADMAP]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-3e|3e Ortak varlıklar ve referanslar]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4|4 Eski kaynak]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-4a|4a Onaylı temizlik listesi]] · sıra —
  - [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5|5 Harita geçişi]] · sıra —
    - [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5a|5a Geçiş planı]] · sıra —
    - [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5b|5b Onaylı geçiş]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-6|6 Gerçek envanter]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-6a|6a Masaüstü envanteri yeniden]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-6b|6b Proje sınıflaması]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-7|7 Silme güvencesi]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-7a|7a Yol etkisi sorgusu]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-7b|7b Karantina]] · sıra —
- **[[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir|FAZ 6 C diski ve fiziksel düzen (2. parça)]]**
  - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-8|8 Claude kalıntıları]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-8a|8a Kalıntı taraması]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-8b|8b Tek klasöre toplama]] · sıra —
  - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-9|9 Yeni proje yeri]] · sıra —
    - ★ [[FAZ 6 C diski ve fiziksel düzen 2 — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-9a|9a Kök önerisi]] · sıra —
- ~~[[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit]]~~
- ~~[[FAZ 7 Profesyonel kokpit 2 — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit (2. parça)]]~~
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
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-7|7 Sorgu düzeltmesi: FAZ 9 teslim planı (EKO-DOG-6a), Ekosistem bitince global `[kos] yalniz = ["EKO"]] · sıra —
  - ★ [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-8|8 Genel kullanıcı yolu denemesi: eko kapalıyken temiz kurulum]] · sıra —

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
- -- **[[Ekip kipi — her makine bağımsız geliştirici|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici]]**
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-1|1 Ref sahipliği]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-2|2 Paylaşılan durum ayrımı]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-3|3 `yh kos --ekip`]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-4|4 `yh ekip al`]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-5|5 SSH uzak ajan yuvasını sil; yh uzak ve tam takım uzak kalır]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-6|6 Laptop tarifi ve gerçek deneme]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-7|7 yh ekip devral komutu]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-8|8 Tam kurulum: yh'nin makinede gerekenleri denetlenir, eksikler onayla kurulur]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-9|9 Makineden makineye koşu başlatma ve iş alma sırası]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-12|12 Çözüm: Skill önerisi: «mot-ekp» iş türü tekrarlıyor]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-21|21 Çözüm: ekip al boş test seçimini geçti sayıyor]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-22|22 Çözüm: ekip al seçicisi depo çapı bekçi testlerini atlıyor]]~~
  - ~~[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-23|23 Çözüm: Elle commit test kapısından geçmiyor]]~~
  - ▶ **[[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-24|24 Çözüm: Bölünmüş üst madde sahipliği alan kilidini tutuyor]]** · sıra 1
- ~~[[Ekip kipi 2 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (2. parça)]]~~
- -- **[[Ekip kipi 3 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (3. parça)]]**
  - ~~[[Ekip kipi 3 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-20|20 Harita notu birleştirme: geri bırakılan madde ile kapanış çakışıyor]]~~
  - ★ [[Ekip kipi 3 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-25|25 test_bekci ana dalda kırık: K-0659 cevabındaki öteki proje adı bekçiye takılıyor]] · sıra 9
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
- -- **[[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (27. parça)]]**
  - ~~[[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-132|132 Boştaki makine kendi kapsamı dışından uygun işi ödünç alır]]~~
  - ~~[[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-134|134 ekip al KIRIK: düşen testin hata satırları saklansın; test_iki_yuva_ayni_anda_cakisan_beklemede havuzlu takımda kararsız]]~~
  - -- [[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137|137 Sınama kuyruğu]] · sıra 6
    - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137a|137a Sınama durum modeli]]~~
    - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137b|137b Ref kuyruğu]]~~
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137c|137c Geçici dalda koşu]] · sıra 6
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-137d|137d Elle commit kuyruğa]] · sıra 10
  - ★ [[Plan yürütücü 27 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138|138 Test seviyeleri]] · sıra 7
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138a|138a Zincirleme seçici]] · sıra 7
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-138b|138b L0–L3 seviyeleri]] · sıra 11
- -- **[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (28. parça)]]**
  - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-135|135 Ekip dalı sınanırken sürücü canlı aşama yazar; panel takılma sanmaz]]~~
  - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-136|136 Kapısı kapalı son evre maddesi [/] kalınca iki makinenin koşusu bekliyor]]~~
  - -- [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139|139 Makine profili ve politika]] · sıra 5
    - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139a|139a Ölçülen profil]]~~
    - ~~[[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139b|139b Sınama politikası]]~~
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139c|139c test_kos bölme]] · sıra 5
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139d|139d Sürücü son PASS SHA'sı]] · sıra 8
    - ★ [[Plan yürütücü 28 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-139e|139e Gitea gece tek koşu]] · sıra 12
- ~~[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde|Sinir ağı]]~~
- ~~[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu]]~~
- ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (2. parça)]]~~
- ~~[[Sorgu 3 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (3. parça)]]~~
- ~~[[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (4. parça)]]~~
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
