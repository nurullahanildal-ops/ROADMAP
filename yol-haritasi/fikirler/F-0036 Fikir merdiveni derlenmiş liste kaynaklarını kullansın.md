---
tur: fikir
id: F-0036
durum: yerlesti
kaynak: kisi
tarih: 2026-11-30
boyut: S
dogrulandi: hayir
maddeler: mot-bey-8, mot-bey-8a, mot-bey-8b
ilerleme: 3/3
uygulandi: 2026-11-30
---
# F-0036 Fikir merdiveni derlenmiş liste kaynaklarını kullansın

## Amaç

Hazır açık kaynak basamağında aday depo/API serbest arama yerine derlenmiş dizinlerden (awesome, public-apis, build-your-own-x) daha az tokenle bulunsun

## Kabul

`skills/yh/reference/fikir.md` 3. basamakta awesome dizini + public-apis, 5. basamakta build-your-own-x yazılı; dış tarama tablosunda adayın hangi listeden geldiği notta; liste kaynaklı aday da `yh fikir dogrula` ile GitHub'dan doğrulanır (test).

## Boyut gerekçesi

S: belge satırı + bir doğrulama testi; yeni modül yok.

## İç tarama

`yh sor benzer`: kayıt yok. fikir.md merdiveni 3. basamakta yalnız serbest arama tarif ediyor. everything-claude-code zaten 2026-11-30 denetiminde işlendi (MOT-VRM R-01..R-20, F-0020).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| sindresorhus/awesome | ? | ? | CC0-1.0 | md | 3 | kullan | konu → awesome-X listesi; 3. basamakta ilk dizin |
| public-apis/public-apis | ? | ? | MIT | md | 2 | kullan | dış API gerekiyorsa aday (auth / HTTPS / CORS sütunları) |
| codecrafters-io/build-your-own-x | ? | ? | ? | md | 2 | ilham | 5. basamakta en küçük yapı için örnek yol |
| affaan-m/everything-claude-code | ? | ? | MIT | js | 2 | ilham | zaten yapıldı (MOT-VRM, F-0020) |
| ryanmcdermott/clean-code-javascript | ? | ? | MIT | js | 0 | reddet | JS stil; yh Python, ruff+mypy var |
| kettanaito/naming-cheatsheet | ? | ? | MIT | md | 0 | reddet | genel adlandırma; kod kalitesi denetimi yapıldı |
| google/styleguide | ? | ? | ? | html | 0 | reddet | çok dilli stil rehberi; ruff kapsıyor |
| goldbergyoni/javascript-testing-best-practices | ? | ? | ? | md | 1 | reddet | JS test; test güvenliği MOT-VRM'de |
| freeCodeCamp/freeCodeCamp | ? | ? | BSD-3-Clause | ts | 0 | reddet | ders platformu, yol haritası değil |
| TheOdinProject/curriculum | ? | ? | ? | md | 0 | reddet | müfredat, yol haritası değil |

## Sorgular

Kişinin verdiği 10 depo; README düzeyi, indirme yok.

## Seçilen yol

Kullan: derlenmiş dizinler merdivenin kaynak listesine girer. Kopyalanacak kod yok (depolar liste / belge).

## Neden hazırı değil

Hazır kullanılıyor; yeni yapı yalnız belge satırı.

## Lisans

Kod alınmıyor; listelere yalnız bağlantı verilir.

## Yapı taslağı

alan: MOT-BEY

- 1 Fikir merdiveni derlenmiş liste kaynaklarını kullansın
  - 1a fikir.md 3. basamak awesome + public-apis, 5. basamak build-your-own-x; dış tarama notunda liste kaynağı (belge)
  - 1b Liste kaynaklı aday da `yh fikir dogrula` ile GitHub'dan doğrulanır (test)

## Etki

Hazır basamağında daha az token, daha isabetli aday; benzerini bularak mimariye yardım güçlenir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-8a|MOT-BEY-8a]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-8b|MOT-BEY-8b]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-8|MOT-BEY-8]]
<!-- /yh:baglar -->
