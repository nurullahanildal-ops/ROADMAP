---
tur: fikir
id: F-0083
durum: yerlesti
kaynak: kisi
tarih: 2026-12-07
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: eko-dsk-5, eko-dsk-5a, eko-dsk-5b
ilerleme: 3/3
uygulandi: 2026-12-10
---
# F-0083 Eski düzenli projelerin haritası ROADMAP'e taşınır

## Amaç

Eski düzenle (harita projede) kurulmuş projelerin haritası ROADMAP deposunda projeler/<ad>/'a manifestli taşınır; projede yalnız hafif .yolharitasi.toml kalır

## Kabul

- Her eski düzenli kayıtlı proje için harita (`yol-haritasi/`, hafıza, kilometre, `_durum`) ROADMAP'te `projeler/<ad>/`'a
  manifestle taşınır: hash eşit, madde / karar / fikir sayısı eşit, `yh dogrula` 0 hata.
- Projede yalnız hafif `.yolharitasi.toml` kalır; projenin kod git geçmişi değişmez, eski harita yeri kişi onayıyla silinir.
- Geçiş sırası: yedek → doğrula → kopya → hash → ayar düzelt → `yh proje liste` eşit → test.
- Ön koşul: F-0082 (EKO-CKR-6, EKO-CKR-7) bitmiş.

## Boyut gerekçesi

M: taşıma motoru FAZ 6 manifestinden (EKO-DSK-1) gelir; burada yalnız harita türüne özel adımlar ve proje başına doğrulama var.

## İç tarama

Merdiven 1: projede var. EKO-DSK-1 manifest motoru (yedek, hash, geri alma) ve EKO-DSK-3 onaylı taşıma dalgaları yeniden
kullanılır; harita yeri ve hafif kimlik F-0082'den (K-0362: `projeler/<ad>/`). Eski düzenli projeler `yh proje liste`
çıktısından (bugün Doublepc). Kaynak: /yh-fikir F-0082 öneri 4 (K-0360).

## Dış tarama

Merdiven 1. basamakta durdu: taşıma motoru projede (EKO-DSK). Dış depo gerekmiyor.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Ağ sorgusu yapılmadı (merdiven 1).

## Seçilen yol

Kendimiz: EKO-DSK manifest motorunun üstüne harita geçiş adımı (K-0360 öneri 4).

## Neden hazırı değil

Harita yh'nin kendi biçimi; taşıma motoru zaten FAZ 6'da yapılıyor.

## Lisans

Dış kod yok.

## Yapı taslağı

alan: EKO-DSK

- 1 Harita geçişi
  - 1a Geçiş planı | sade: `yh proje gec --kuru <ad>`: eski düzenli projenin harita dosyaları, hedef `projeler/<ad>/`, ayar farkı; hiçbir şey yazılmaz | dosyalar: motor/yolharitasi/proje.py, tests/test_proje_gecis.py
  - 1b Onaylı geçiş | sade: manifestle kopya + hash + ayar düzeltme + `yh dogrula`; eski yer kişi onayıyla silinir; geri alma yolu yazılı | sonra: 1a | dosyalar: motor/yolharitasi/proje.py, tests/test_proje_gecis.py

## Etki

Doublepc ve sonra kaydolan eski projeler. F-0082 bitmeden başlamaz; kokpit Projeler sekmesi tek düzen görür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5a|EKO-DSK-5a]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5b|EKO-DSK-5b]], [[FAZ 6 C diski ve fiziksel düzen — Manifestli, hash doğrulamalı, geri alınabilir#^eko-dsk-5|EKO-DSK-5]]
<!-- /yh:baglar -->
