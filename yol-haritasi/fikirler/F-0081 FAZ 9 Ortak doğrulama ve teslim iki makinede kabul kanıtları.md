---
tur: fikir
id: F-0081
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: M
oncelik: hemen
merdiven: 1
dogrulandi: evet
maddeler: eko-dog-1, eko-dog-1a, eko-dog-2, eko-dog-2a, eko-dog-3, eko-dog-3a, eko-dog-4, eko-dog-4a, eko-dog-5, eko-dog-5a, eko-dog-5b, eko-dog-6, eko-dog-6a
ilerleme: 0/13
---
# F-0081 FAZ 9 Ortak doğrulama ve teslim: iki makinede kabul kanıtları

## Amaç

Ekosistem kabul koşulları gerçek iki makinede kanıtlanır; teslim raporu ve ekleme rehberi

## Kabul

- Git (9), Ekosistem (8), Bilgi (5), Dosya (5) ve Kokpit (7) kabul koşulunun her biri raporda kanıtlı (komut çıktısı, SHA, test sonucu).
- Arayüz maddeleri `kişi:` onaylı.
- Gitea yedeği ayrı yere geri yüklenip depolarla karşılaştırılmış.
- TASARIM §32'de yeni proje / model / ajan / özellik ekleme adımları var.

## Boyut gerekçesi

M: yeni kod yok; önceki fazların komut ve testleri gerçek iki makinede yürütülür, rapor yazılır.

## İç tarama

- `yh eko kapi laptop` (F-0074), `yh eko saglik git` ve `gitea dump` (F-0073), indeks testleri ve ölçüm raporu (F-0077), taşıma manifestleri (F-0078), kokpit göç testi (F-0079).
- `yh bitti` kanıt kapısı ve `kişi:` onayı mekanizması projede var.

## Dış tarama

Merdiven 1. basamakta durdu: doğrulama araçları önceki fazlarda ve projede var. Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer "kabul"`, `"teslim"`, `"iki makine doğrulama"`: aynı iş yok.

## Seçilen yol

Önceki fazların komutları ve testleri gerçek iki makinede yürütülür; kanıtlar tek teslim raporunda toplanır.

## Neden hazırı değil

Kanıt komutları önceki fazlarda hazırlanır; bu faz yalnız onları birlikte yürütür ve raporlar.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-DOG

- 1 Git ve ekip
  - 1a Gerçek iki makine | sade: push / pull, bağımsız dallar, PR + merge, eşzamanlı sahiplik, iki yönlü başlatma, çakışma, bağlantı kesintisi | dosyalar: yol-haritasi/rapor/
- 2 Ekosistem | sonra: 1
  - 2a Proje geçişi, hata etkisi, yinelenmezlik, model ve kaynak | sade: senaryo başına kanıt | dosyalar: yol-haritasi/rapor/
- 3 Kokpit gözle | sonra: 1
  - 3a Kişi kontrolü | sade: dosya ve çıktı açma, panel taşıma / boyut / kayıt, iki makine görünümü; `kişi:` onayı | dosyalar: yol-haritasi/rapor/
- 4 Bilgi ve token | sonra: 1
  - 4a Ölçüm raporu | sade: FAZ 5 tabanı ile karşılaştırma; değişmeyen dosya tekrar okunmuyor | dosyalar: yol-haritasi/rapor/
- 5 Dosya sistemi ve yedek | sonra: 1
  - 5a C diski denetimi | sade: kanonik yerler, git fsck + log eşit, geri alma denemesi, orijinaller korunmuş | dosyalar: yol-haritasi/rapor/
  - 5b Yedekten geri yükleme | sade: Gitea dump ayrı yere geri yüklenir, depolar karşılaştırılır | sonra: 5a | dosyalar: yol-haritasi/rapor/
- 6 Teslim | sonra: 2, 3, 4, 5
  - 6a Teslim raporu ve ekleme rehberi | sade: yeni proje / model / ajan / özellik ekleme adımları (TASARIM §32), son devir | dosyalar: docs/TASARIM.md, yol-haritasi/rapor/

## Etki

Ekosistem hedefinin bitti kanıtı. FAZ 9 kilometresi, FAZ 4–8 kilometrelerinin hepsi kapanınca açılır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-1a|EKO-DOG-1a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-1|EKO-DOG-1]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-2a|EKO-DOG-2a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-2|EKO-DOG-2]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-3a|EKO-DOG-3a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-3|EKO-DOG-3]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-4a|EKO-DOG-4a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-4|EKO-DOG-4]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5a|EKO-DOG-5a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5b|EKO-DOG-5b]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-5|EKO-DOG-5]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-6a|EKO-DOG-6a]], [[FAZ 9 Ortak doğrulama ve teslim — Bütün kabul koşulları gerçek iki makinede kanıtlanır#^eko-dog-6|EKO-DOG-6]]
<!-- /yh:baglar -->
