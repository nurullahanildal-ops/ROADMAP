# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%97 bitti** (536 / 549) · v0.1 %93 · bitiş ~1 gün

**Kilometre taşları:** v0.1 Özel yetenek reposu %93 · v1.0 Açık sürüm %75

▶ **Şimdi:** [[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-3c|MOT-VRM-6b-3c Limit sorgu çağrısı (claude -p stream-json) saglayici.py'ye, limit.json biçimi aynı]] · Motor › Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (5. parça) › 6 › 6b › 6b-3 › 6b-3c
**Sıradaki:** 2. [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-8a|MOT-VRM-8a]] · 3. [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9b|MOT-VRM-9b]] · 4. [[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6c|MOT-VRM-6c]]
**Açık sorunlar (3):** [[S-0042 yh kos teşhis (dış) git-town bu makinede hâlâ kuru|S-0042]] · [[S-0043 yh kos teşhis (dış) git-town hâlâ kurulu değil (gi|S-0043]] · [[S-0044 yh kos teşhis (dış) Bu madde ancak git-town kurulu|S-0044]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~1 gün · güven orta (545 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %97"]
  P --> K1["Eklenti %100"]
  P --> K2["Yayın · son evre %91"]
  M0(["v0.1 Özel yetenek reposu"])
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
  - ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-28|28 Sapma: yarim mimari / backend / yapi düz çalışınca zincire yazılmıyor, bitiş kartı 'Eksik' diyor; skill komutları kayıt yazmıyor (ikinci proje denemesi)]]~~
  - ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-29|29 Sapma: ağaç adımı aynı başlıklı kardeş maddeler üretiyor; sorgu taraması 17 yinelenen, 5 soruyu onay turuna yığıyor (ikinci proje denemesi)]]~~
  - -- [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30|30 Deney ve araçlar]] · sıra —
    - ⛔ [[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-30a|30a Dal aracı geçici depoda deney: etkileşimsiz kullanım, uzak depo yokken davranış, birleştirme ve geri alma]] · sıra — · S-0042
    - ~~[[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-30b|30b Araç denetimi: dal aracı, uvx, npx var mı; yoksa Türkçe kurulum adımı, kurmaz sorar]]~~
  - ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak#^mot-bas-37|37 Güvenlik kaydı]]~~
- ~~[[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (6. parça)]]~~
- ~~[[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (7. parça)]]~~
- ~~[[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (8. parça)]]~~
- -- **[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (9. parça)]]**
  - ⛔ [[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-49|49 İstek I-0005: sorun S-0042 için çözüm üret]] · sıra — · S-0043
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-50|50 Dış sorun için gelen panel isteği ajana çözüm maddesi açmasın; dış engel kalkana dek bekletsin (istek.uygula dis türünü ayırsın)]]~~
  - ⛔ [[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-51|51 İstek I-0008: sorun S-0043 için çözüm üret]] · sıra — · S-0044
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-52|52 yh-isci ajan gövdesine güvenlik açığı kayıt satırı (korunan yol, elle)]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-53|53 Bitiş kartında Mimari ve Sıra satırları yalnız başlık gösteriyor (# Mimari denetim…, # Yeni sıra…), özet yok]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-54|54 Sorgu düzeltmesi: MOT-BAS-2i gerçek ikinci projede uçtan uca deneme olarak [x] işaretli. Kanıtı is]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-55|55 Sorgu düzeltmesi: İki KRİTİK motor bulgusu ve K-0102'nin başlığı ('tek komutla başlatan akış yok')]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-56|56 Sorgu düzeltmesi: MOT-BAS-46 'önce gerçek bir yarım projede elle denenir' koşulunu taşıyor ama [x]]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-57|57 yh-kur: Amaç adımının düğümü belgede yazılsın]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-58|58 Toplama yh'nin kendi dosyalarını kişinin commit'siz işi saymasın]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-59|59 Güvenlik taraması tırnaklı SQL birleştirmesini de yakalasın]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-60|60 Onay turunda liste değişince konu sonsuza dek beklemesin]]~~
  - ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-61|61 Amaç sorusu onay turunda ikinci kez sorgu bulgusu olarak gelmesin]]~~
- ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (10. parça)]]~~
- **[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (11. parça)]]**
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
- ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (7. parça)]]~~
- ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (8. parça)]]~~
- ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (9. parça)]]~~
- ~~[[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (10. parça)]]~~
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
- ~~[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde|Sinir ağı]]~~
- ~~[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu]]~~
- ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (2. parça)]]~~
- ~~[[Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı]]~~
- -- **[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (2. parça)]]**
  - ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-4|4 Aşama 3 — bağlam penceresi ve mekanik oturum kaydı (R-05, R-06, R-11)]]~~
  - -- [[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5|5 Aşama 4 — belge ve kod tutarlılığı (K-0177, K-0180; R-07, R-18)]] · sıra 5
    - ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5a|5a TASARIM.md üst durum satırı ve §3 ağacı gerçeğe uysun (K-0180)]]~~
    - ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5b|5b Sorgula J geçişi: TASARIM §3 ağacı ve durum satırı ↔ gerçek dizin (R-07)]]~~
    - ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5c|5c Devir kartı canlı durumla çelişmesin (R-18)]]~~
    - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5d|5d J geçişini sorgula tara'ya bağla (GECISLER, test_sorgu_tara A–J, sorgu_uygula ONERI, reference/sorgula.md)]]~~
    - ★ [[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-5e|5e Pano devir kartı bayat işaretini devir.tazelik'ten alsın]] · sıra 5
  - -- [[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6|6 Aşama 5 — Claude adaptör sınırı ve model kademeleri (K-0174, K-0175; R-16)]] · sıra 1
    - ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6a|6a Model ve efor kademeleri ayardan okunsun; varsayılan aynı (K-0175)]]~~
    - -- [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b|6b İnce Claude Code adaptörü: oturum başlat, kullanım ayıkla, kayıt yeri, kanca girdisi (R-16)]] · sıra 1
      - ~~[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-1|6b-1 Sağlayıcı modülü ve kayıt yeri: Claude ayar dizini, oturum kaydı yolu, hesap etiketi tek yerde]]~~
      - ~~[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-2|6b-2 Kanca girdisi sağlayıcıdan: Claude kanca JSON'u okuma, alt oturum ayırma, karşılandı dosyası yeri]]~~
      - -- [[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-3|6b-3 Kullanım ayıklama sağlayıcıdan: stream-json ölçümü ve hesap limiti okuma]] · sıra 1
        - ~~[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-3a|6b-3a Kullanım ve limit ayıklama saglayici.py'de: ağaçtaki yarım taşımayı doğrula, testle kapat]]~~
        - ~~[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-3b|6b-3b Alt ajan kullanım toplama ve ölçüm kaydı saglayıcı üzerinden, kayıt biçimi aynı]]~~
        - ▶ **[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-3c|6b-3c Limit sorgu çağrısı (claude -p stream-json) saglayici.py'ye, limit.json biçimi aynı]]** · sıra 1
      - ★ [[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6b-4|6b-4 Oturum başlatma sağlayıcıdan: claude -p komutu, bayraklar, hesap ortamı]] · sıra 7
    - ★ [[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-6c|6c Koşucu tekrar kademesi ve madde efor denetimi ayardaki kademeleri kullansın; TASARIM §9 ayar anahtarları yazılsın (K-0175)]] · sıra 4
- -- **[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (3. parça)]]**
  - ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-7|7 Aşama 6 — ders hafızası ve proje kimliği (K-0178; R-15, R-20)]]~~
  - ★ [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-8|8 Aşama 7 — yarım hattında yeniden denetim (R-09)]] · sıra 2
    - ★ [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-8a|8a Yarım hat bitişinde taban yeniden alınsın; önce / sonra kıyası (R-09)]] · sıra 2
  - -- [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9|9 Aşama 8 — kalite ve bakım (R-12, R-13, R-14, R-19)]] · sıra 3
    - ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9a|9a Ruff C901, BLE, RUF100 önce rapor kipinde (R-12)]]~~
    - ★ [[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9b|9b JS @ts-check ve JSDoc: kokpit.js ve extension.js (R-13, K-0176)]] · sıra 3
    - ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9c|9c Olay günlüğü arşiv / özet: geriye uyumlu (R-14)]]~~
    - ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-9d|9d CLI dağıtıcısı: komut → işlev eşlemesi, davranış değişmeden küçük bölme (R-19)]]~~
  - ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-11|11 kos.md bağlam penceresi satırı ve proje ayarına [kos.pencere_tahmin] örneği (R-05 sonrası)]]~~
- -- **[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (4. parça)]]**
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-10|10 Pencere testi geçici klasör silinirken dosya kilidine takılmasın]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-12|12 TASARIM §26.1 token tavanı satırı K-0185'e uysun (2,5 M uyar, durdurma yok)]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-13|13 Olay arşivini bağla: yh komutu ya da kos sonunda eşik aşınca arsivle; sık okuyanlar arsiv=False]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-14|14 Sorgu düzeltmesi: K-0179 hâlâ 'sayısal eşik YOK (ERTELENDİ)' diyor; K-0185 bugün 2,5 M'de uyar, du]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-15|15 İstek I-0010: sorun S-0045 için çözüm üret]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-16|16 İstek I-0011: sorun S-0046 için çözüm üret]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-17|17 İstek I-0012: sorun S-0047 için çözüm üret]]~~
  - ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-18|18 İstek I-0013: sorun S-0048 için çözüm üret]]~~
  - ★ [[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-19|19 Kanca testi PreCompact kancasını beklemiyor]] · sıra 6
- **[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (5. parça)]]**
- ~~[[Çekirdek — motorun çekirdeği|Çekirdek]]~~
- ~~[[Çekirdek 2 — motorun çekirdeği|Çekirdek (2. parça)]]~~

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum]]~~
- ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır|Eklenti ve kurulum (2. parça)]]~~

### Yayın (son evre)

- -- **[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + ikinci projede "projeme kur" ile]] · sıra 9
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
    - ★ [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra 9
    - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n|1n Repo açılınca plugin.json repository / homepage / author, marketplace owner ve README <repo-url> doldurulur; görünen ad için gizlilik istisnası]]~~
  - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-9|9 Çözüm: test_kur 3 testi alt ajan kabuğunda stdout None ile kırılıyor (PowerShell'de 6/6)]]~~
- ~~[[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (3. parça)]]~~
- ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (4. parça)]]~~
- **[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (5. parça)]]**
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12|12 Gerçek ikinci projede yarım hat baştan sona denenir]] · sıra 8
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-13|13 Token tasarrufu ikinci projede gerçek sayımla ölçülür]] · sıra —
  - ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-14|14 Bekçi öteki projenin adını depo dışındaki listeden arasın]]~~ (iptal)

<!-- /yh:roadmap -->
