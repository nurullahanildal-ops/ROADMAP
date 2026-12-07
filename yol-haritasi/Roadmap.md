# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%89 bitti** (974 / 1083) · FAZ %90 · bitiş ~2 gün

**Kilometre taşları:** ~~FAZ 0 Keşif ve ana plan~~ · FAZ 1 Ortak Git altyapısı %90 · FAZ 2 Laptop katılım kapısı %0 · FAZ 3 Ortak sözleşmeler ve çekirdek %0 · FAZ 4 Ortak beyin ve beceriler %0 · FAZ 5 Bilgi indeksi ve token %0 · FAZ 6 C diski ve fiziksel düzen %0 · FAZ 7 Profesyonel kokpit %0 · FAZ 8 VAREZ tam entegrasyon %0 · FAZ 9 Ortak doğrulama ve teslim %0 · v0.1 Özel yetenek reposu %88 · v1.0 Açık sürüm %75

▶ **Şimdi:** [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|EKO-GIT-10 Gitea Actions runner: CI yerelde koşsun]] · Ekosistem › FAZ 1 Ortak Git altyapısı (2. parça) › 10
**Sıradaki:** 2. [[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-161|MOT-BAS-161]] · 3. [[Düzen — her madde yerli yerinde#^mot-dzn-4a|MOT-DZN-4a]] · 4. [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21c|MOT-VRM-21c]]
**Bekleyen sorular (1):** [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|EKO-GIT-20]]
**Açık sorunlar (1):** [[S-0088 yh kos teşhis (bağımlılık) MOT-KOS-119 kodu kendi|S-0088]]
**Bitiş:** en iyi ~1 gün · olası ~2 gün · kötü ~2 gün · güven orta (951 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Ekosistem %36"]
  P --> K1["Motor %98"]
  P --> K2["Eklenti %100"]
  P --> K3["Yayın · son evre %86"]
  M0(["FAZ 0 Keşif ve ana plan ✓"])
  M1(["FAZ 1 Ortak Git altyapısı"])
  M0 --> M1
  M2(["FAZ 2 Laptop katılım kapısı"])
  M1 --> M2
  M3(["FAZ 3 Ortak sözleşmeler ve çekirdek"])
  M2 --> M3
  M4(["FAZ 4 Ortak beyin ve beceriler"])
  M3 --> M4
  M5(["FAZ 5 Bilgi indeksi ve token"])
  M4 --> M5
  M6(["FAZ 6 C diski ve fiziksel düzen"])
  M5 --> M6
  M7(["FAZ 7 Profesyonel kokpit"])
  M6 --> M7
  M8(["FAZ 8 VAREZ tam entegrasyon"])
  M7 --> M8
  M9(["FAZ 9 Ortak doğrulama ve teslim"])
  M8 --> M9
  M10(["v0.1 Özel yetenek reposu"])
  M9 --> M10
  M11(["v1.0 Açık sürüm"])
  M10 --> M11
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
- -- **[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı]]**
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-1|1 Makine kimliği]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-2|2 Sağlayıcı adaptörü]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-3|3 Gitea kurulumu]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-4|4 Hesap, depo, ayna]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-5|5 Ekip kipi genişler]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-6|6 Yedek]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-7|7 Laptop katılım paketi]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-8|8 Çözüm: Skill önerisi: «eko-git» iş türü tekrarlıyor]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-9|9 Çözüm: Tam takım kırık: 4 test düştü (5120ca8a)]]~~
  - -- [[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-11|11 Çözüm: Skill sağlığı: «eko-git» eşik aştı]] · sıra 10
    - [[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-11a|11a SKILL.md doğrula ve taslağı temizle]] · sıra 10
    - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-11b|11b Kullanıcı skill kopyasını güncelle]]~~
    - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-11c|11c S-0098 kapat]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-21|21 Çözüm: Tam takım kırık: 1 test düştü (bf1c567a)]]~~
- -- **[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (2. parça)]]**
  - ▶ **[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-10|10 Gitea Actions runner: CI yerelde koşsun]]** · sıra 1
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-12|12 Gitea PR işlemleri sağlayıcı adaptörüne taşınır]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-13|13 Gerçek Gitea'da ref yarışı ve PR denemesi]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-14|14 Ekip PR testleri sağlayıcıya göre güncellenir, ekip_kos geçici adları kalkar]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-15|15 test_saglayici'de hiç koşmayan iki test sınıf içine alınır]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-16|16 Gitea servisi Uygulama Denetimi'ne takılıyor: kalıcı açılış yolu]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-17|17 kur.ps1 app.ini: SSH kullanıcısı git, adres LAN IP]]~~
  - ~~[[FAZ 1 Ortak Git altyapısı 2 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-18|18 Gitea'ya git itmesinin kimlik yolu laptop katılımına yazılır]]~~
- -- **[[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü|FAZ 1 Ortak Git altyapısı (3. parça)]]**
  - ~~[[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-19|19 Gitea günlük yedek görevi (dump.ps1, SYSTEM) Uygulama Denetimi'ne takılıyor mu: dene, takılırsa kişi oturumuna taşı]]~~
  - ❓ [[FAZ 1 Ortak Git altyapısı 3 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-20|20 Kurulu Gitea'ya git@10.77.0.1 ayarını uygula (gitea durdur, kur.ps1 -Kur, başlat) ve laptop'tan SSH klonu dene]]
- **[[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır|FAZ 2 Laptop katılım kapısı]]**
  - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1|1 Laptop hazırlığı]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1a|1a Salt okunur denetim]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-1b|1b Devir kartı üret]] · sıra —
  - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2|2 Laptop katılımı]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2a|2a Kurulum ve klon]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2b|2b İlk bağımsız görev]] · sıra —
  - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3|3 Kesin kabul kapısı]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3a|3a İki yönlü Git]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3b|3b Sahiplik yarışı ve merge]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-3c|3c `yh eko kapi laptop`]] · sıra —
  - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-4|4 Paralel başlangıç]] · sıra —
    - ★ [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-4a|4a Paralel devir kartı]] · sıra —
- **[[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek]]**
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1|1 Katalog çekirdeği]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1a|1a Sürümlü şema]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1b|1b Proje kaydı]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1c|1c Makine kaydı]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-1d|1d Modül yalıtımı]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2|2 Grafik veri modeli]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2a|2a Düğüm ve kenar]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-2b|2b Etki sorgusu]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3|3 Koordinatör sözleşmesi]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3a|3a Görev dağıtım kuralı]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-3b|3b Proje geçiş kartı]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4|4 Kokpit modül iskeleti]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4a|4a extension.js bölünür]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4b|4b Panel kayıt defteri]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4c|4c 12 sekme kabuğu]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-4d|4d Veri sözleşmesi]] · sıra —
  - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-5|5 Windows uyumluluk]] · sıra —
    - ★ [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-5a|5a Yol testleri]] · sıra —
  - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6|6 Harita ROADMAP'te: kod kökü ile harita kökü ayrılır]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6a|6a Ayar ayrımı]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6b|6b Kök varsayımı kalkar]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6c|6c İki depoya commit]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-6d|6d Uçtan uca]] · sıra —
  - [[FAZ 3 Ortak sözleşmeler ve çekirdek — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7|7 yh-kur kaydol akışı]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7a|7a `yh proje kaydol <yol>`]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7b|7b yh-kur skill'i kaydola döner]] · sıra —
    - [[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör#^eko-ckr-7c|7c Eski düzen uyarısı]] · sıra —
- **[[FAZ 3 Ortak sözleşmeler ve çekirdek 2 — Şemalar, proje ve makine kaydı, grafik modeli, koordinatör|FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça)]]**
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
- **[[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren|FAZ 7 Profesyonel kokpit]]**
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-1|1 Gömülü kütüphaneler]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-1a|1a dockview + cytoscape.js]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2|2 Panel yerleşimi]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2a|2a dockview yerleşimi]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-2b|2b Göç testi]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3|3 Genel Bakış ve Bilgisayarlar]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3a|3a İki makine canlı]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-3b|3b Genel Bakış]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4|4 Projeler ve Ekosistem Haritası]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4a|4a Proje kartları ve seçici]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-4b|4b Ekosistem grafiği]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5|5 Dosya Merkezi]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5a|5a TreeView]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-5b|5b Eylemler]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6|6 Ajanlar ve çıktı kartları]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6a|6a Çıktı kartı]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-6b|6b Kişi işlem kartı]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-7|7 Kalan sekmeler]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-7a|7a İş Listesi, Git / Ortak Depolar, Bilgi ve Kararlar, Skills / MCP / Hooks, Modeller, Ayarlar]] · sıra —
  - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-8|8 Veri uçları]] · sıra —
    - ★ [[FAZ 7 Profesyonel kokpit — 12 sekmeli, panel yerleşimli, iki makineyi gösteren#^eko-kpt-8a|8a `yh eko … --json`]] · sıra —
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
- -- **[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (20. parça)]]**
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-155|155 Önlem: Skill önerisi maddesi .claude yazımında kişiye bağlı]]~~
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-156|156 Yarım projeye kurulumda deneme kalıntısı, bayat CANLI.md ve öteki proje adı sızıntısı önlenir]]~~
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-157|157 Önlem: Uzak ajan istemi ssh stdin'inden 4 KB üstünde takılır]]~~ (iptal)
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-158|158 Önlem: Koşu durunca CANLI.md eski kalıyor]]~~
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-159|159 Önlem: Testler TEMP'i yh-örnek klasörleriyle doldurdu]]~~
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-160|160 Önlem: Uzak ajan istemi ssh stdin'inden büyükte takılır; scp ile dosya gönder]]~~ (iptal)
  - ★ [[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-161|161 Uzak istem sınırı örnek testte 26 bayt payla geçiyor]] · sıra 2
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-162|162 Önlem: PowerShell -match Türkçe yerelde A-Z kümesi I/i harfini kaçırır]]~~
  - ~~[[Başlangıç hattı 20 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-163|163 Önlem: Tam takımda kendi haritası testi motor kaynaklı geçici durumdan da düşer]]~~
- ~~[[Başlangıç hattı 21 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (21. parça)]]~~
- ~~[[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir]]~~
- ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni|Beyin ve devir (2. parça)]]~~
- ~~[[Beyin ve devir 3 — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir (3. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm — projeyi baştan sona görmek|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (3. parça)]]~~
- ~~[[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi]]~~
- -- **[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi (2. parça)]]**
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-10|10 Devralma raporu]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-11|11 Zincire HEAD]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-12|12 Bilinmeyenler kaydı]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-13|13 Derinlik profili]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-14|14 Güven alanı]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-15|15 Ölü kod güvenli tarafta]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-16|16 Modül düzeyi döngü]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-17|17 Salt okuma denetçi ajan]]~~
  - ~~[[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-18|18 Karakterizasyon testi kuralı]]~~
  - ★ [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19|19 Büyük işte bağımsız gözden geçirme]] · sıra 11
    - ★ [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-19a|19a Kapanış denetimi]] · sıra 11
- ~~[[Devralma metodolojisi 3 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu|Devralma metodolojisi (3. parça)]]~~
- -- **[[Düzen — her madde yerli yerinde|Düzen — her madde yerli yerinde]]**
  - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-1|1 Taşıma çekirdeği: aynı projede alan değiştirme]]~~
  - -- [[Düzen — her madde yerli yerinde#^mot-dzn-2|2 Projeler arası taşıma]] · sıra 6
    - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-2a|2a Hedef projeyi çözme ve yazma sınırı]]~~
    - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-2b|2b Projeler arası bağ ve kaynak izi]]~~
    - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-2c|2c Motor ekleme ön koşulu]] · sıra 6
  - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-3|3 Sorgula L / M / N geçişleri]]~~
  - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-4|4 Oluşturma kapısı]] · sıra 3
    - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-4a|4a Yeni maddede yer ve sıra denetimi]] · sıra 3
  - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-5|5 Tüm projeler tek tur]] · sıra 7
    - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-5a|5a Sorgula düzen turu]] · sıra 7
    - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-5b|5b Belge]] · sıra 8
    - ★ [[Düzen — her madde yerli yerinde#^mot-dzn-5c|5c Gerçek deneme]] · sıra 12
  - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-6|6 Çözüm: Skill önerisi: «mot-dzn» iş türü tekrarlıyor]]~~
  - ~~[[Düzen — her madde yerli yerinde#^mot-dzn-7|7 Çözüm: Tam takım kırık: 2 test düştü (43eaea76)]]~~
- **[[Düzen 2|Düzen — her madde yerli yerinde (2. parça)]]**
- -- **[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici]]**
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-1|1 Ref sahipliği]]~~
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-2|2 Paylaşılan durum ayrımı]]~~
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-3|3 `yh kos --ekip`]]~~
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-4|4 `yh ekip al`]]~~
  - -- [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5|5 SSH uzak ajan yuvasını sil; yh uzak ve tam takım uzak kalır]] · sıra 13
    - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5a|5a Kod ve testler]]~~
    - ★ [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5b|5b Harita ve belge]] · sıra 13
  - -- [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6|6 Laptop tarifi ve gerçek deneme]] · sıra —
    - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6a|6a Tarif]]~~
    - ★ [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-6b|6b Gerçek deneme]] · sıra —
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-7|7 yh ekip devral komutu]]~~
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-8|8 Tam kurulum: yh'nin makinede gerekenleri denetlenir, eksikler onayla kurulur]]~~
  - ~~[[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-9|9 Makineden makineye koşu başlatma ve iş alma sırası]]~~
- ~~[[Ekip kipi 2 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu|Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (2. parça)]]~~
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
- -- **[[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (21. parça)]]**
  - ~~[[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-114|114 Koşu durunca CANLI.md eski kalıyor; kişi koşunun sürdüğünü sanıyor]]~~
  - ~~[[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-117|117 Uzak yuva istemi stdin yerine dosyayla gitsin; 4 KB üstü istemde uzak betik takılıyor]]~~ (iptal)
  - ~~[[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-118|118 Uzak iş hiç başlamadıysa sağlık 90 sn'de düşürsün ve uzakta kalan süreci kapatsın]]~~ (iptal)
  - -- [[Plan yürütücü 21 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119|119 Sürücünün tam test takımı uzak makinede koşsun; ana makinenin işlemcisi ajanlara kalsın]] · sıra 9
    - ~~[[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119a|119a Uzak makinenin Python komutu ayarı ana dala alınsın]]~~
    - ~~[[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119b|119b Tam takım uzakta koşsun, olmazsa yerelde: kod ana dala alınsın]]~~
    - ★ [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-119c|119c Gerçek laptopta tek uzak tam takım denemesi (ana oturum, ssh)]] · sıra 9
- ~~[[Plan yürütücü 22 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (22. parça)]]~~
- **[[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (23. parça)]]**
  - ⛔ [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-122|122 Uzak tam takım ölçümü: aynı HEAD'de yerel ve laptop süresi]] · sıra — · S-0088
  - ★ [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-123|123 Uzak yuva testleri tam takım yükünde kararsız: 3 test düşüyor, tek başına 13/13]] · sıra 14
  - ★ [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-124|124 Elle oturum kalıbı 'ayrı bir Claude oturumu' cevabını tanısın]] · sıra 15
  - ★ [[Plan yürütücü 23 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-125|125 Sorun bildiren panel cevabı (takıldı, hata verdi) onay sayılmasın]] · sıra 16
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
- -- **[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça)]]**
  - ~~[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20|20 Kişiyi bekleme süresi]]~~
  - -- [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21|21 CI yeşil: takım GitHub koşucularında geçsin]] · sıra 4
    - ~~[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21a|21a Windows: TEMP kısa yol (RUNNER~1) ↔ uzun yol karşılaştırması]]~~
    - ~~[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21b|21b Araç testleri koşucudaki kurulu araçlardan yalıtılsın]]~~
    - ★ [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21c|21c Linux: tam takım alt süreci ve Windows'a bağlı kod]] · sıra 4
    - ★ [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-21d|21d Linux: kur_kullanici hesap 'eski' sayımı]] · sıra 5
- ~~[[Çekirdek — motorun çekirdeği|Çekirdek]]~~
- ~~[[Çekirdek 2 — motorun çekirdeği|Çekirdek (2. parça)]]~~
- ~~[[Çekirdek 3 — motorun çekirdeği|Çekirdek (3. parça)]]~~
- ~~[[Çok proje|Çok proje]]~~
- ~~[[Çok proje 2|Çok proje (2. parça)]]~~

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum]]~~
- ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır|Eklenti ve kurulum (2. parça)]]~~
- ~~[[Eklenti ve kurulum 3 — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum (3. parça)]]~~

### Yayın (son evre)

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
    - [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
    - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n|1n Repo açılınca plugin.json repository / homepage / author, marketplace owner ve README <repo-url> doldurulur; görünen ad için gizlilik istisnası]]~~
  - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-9|9 Çözüm: test_kur 3 testi alt ajan kabuğunda stdout None ile kırılıyor (PowerShell'de 6/6)]]~~
- ~~[[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (3. parça)]]~~
- ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (4. parça)]]~~
- -- **[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (5. parça)]]**
  - -- [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12|12 Gerçek ikinci projede yarım hat baştan sona denenir]] · sıra —
    - ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12a|12a Kopyada onay turu 'hepsi' cevabıyla bitirilir, hat 20/20 tamamlanır, ilk devir kartı alınır]]~~
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12b|12b Deneme kaydı: sorulan soru sayısı, takılan adımlar, bulunan hatalar madde olarak bağlanır]] · sıra —
  - [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-13|13 Token tasarrufu ikinci projede gerçek sayımla ölçülür]] · sıra —
  - ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-14|14 Bekçi öteki projenin adını depo dışındaki listeden arasın]]~~ (iptal)
  - ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-15|15 Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli varsayım (gerçek projede çalışma) 'harita b]]~~
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16|16 yh skill'lerini gerçek Claude ile sına]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16a|16a Tetik eval kümesi ve skill-creator ölçümü, rapor]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16b|16b Uçtan uca durum sınaması betiği, elle çalışır]] · sıra —
- ~~[[Herkese açık sürüm 6 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (6. parça)]]~~

<!-- /yh:roadmap -->

<!-- yh:motorlar -->
## Motorlar

Salt okunur; maddeler her motorun kendi haritasında. Değiştirmek için: `yh --kok <motor> …`.

- **Doublepc** · %44 (52 / 116) · yarım yok · sıradaki ALT-ENGEL-1b Katalog + çağırıcı + ilk eylemler (ses köprüsü kuralı K-0061 · 0 soru · [harita](<file:///C:/Projeler/Doublepc/yol-haritasi/Roadmap.md>)
<!-- /yh:motorlar -->
