---
tur: fikir
id: F-0021
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-hrt-27, mot-hrt-27a, mot-hrt-27b, mot-hrt-27c
ilerleme: 4/4
uygulandi: 2026-11-29
---
# F-0021 Komut haritası: komutlar ne yapar ve hangi sırayla verilir, panelde görünür

## Amaç

Kişi haritadan her komutun ne işe yaradığını ve bir akışın hangi komutlar sırayla verilerek ilerlediğini görsün

## Kabul

- Panelde "Komutlar" sekmesi: her komut için ne yapar, ne zaman kullanılır; `commands/` içindeki her komut görünür (test).
- Akış tarifleri adım adım: yeni proje, yarım proje, gündüz koşusu, gece koşusu, fikir, sorgu, yayın; projenin şimdiki aşamasına göre sıradaki komut vurgulu (test).
- Yarım proje tarifi: `/yh-kur` → zincir kendiliğinden (sorular gelir) → `/yh sorular` → `/yh-kos`; `/yh-sorgula` gerekmez.
- Komutlar sadeleşir: `/yh-kos [gece|durum]`, `/yh-yapilanlar [tum]`; `/yh-gece` ve `/yh-tumyapilanlar` takma ad kalır (K-0109) (test).
- Tek kaynak: "Buradan başla" kartı, README ve TASARIM §6 komut tablosu aynı veriden; ruff, mypy, node sınaması temiz.

## Boyut gerekçesi

M: motor veri modülü + panel sekmesi + iki komutun birleşmesi + belge eşitleme; yeni bağımlılık yok.

## İç tarama

- `yh sor benzer`: yalnız K-0062 (sunum haritasında düzey); komut haritası yok, yeni fikir.
- `harita/kokpit.js` `basla()` (MOT-HRT-4c): ilk günlerde 4 komutluk "Buradan başla" kartı; biten iş > 3 olunca kaybolur.
- `commands/*.md` ön bilgisi: `description`, `argument-hint`; komutların kendi tanımı burada.
- TASARIM §6 komut tablosu (motor alt komutları); `kur_kullanici.py` kurulu komut kopyaları.
- `kokpit.js` `eylem()` düğmesi: komutu panelden kopyalar / çalıştırır.

## Dış tarama

Merdiven 1'de durdu: veri (komut ön bilgisi) ve gösterim (panel, eylem düğmesi) projede var; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

Yok.

## Seçilen yol

`motor/yolharitasi/komutlar.py`: `commands/*.md` ön bilgisini okur, akış tariflerini tanımlar; `haritaveri.py` `komutlar` alanına yazar; panel bu veriyi çizer. Sıradaki komut hat aşamasından ve yarım zincirden (MOT-BAS-26) gelir.

## Neden hazırı değil

Komut listesi ve panel zaten yh'nin; dışarıdan alınacak parça yok.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Komut haritası tek kaynak: komut ön bilgisi ve akış tarifleri motor verisinde, haritaveri komutlar alanı (test)
  - 1a Panelde Komutlar sekmesi: komut, ne yapar, ne zaman; tarifler adım adım, sıradaki komut vurgulu, kopyala düğmesi (test)
  - 1b Komut sadeleşmesi: yh-kos gece ve yh-yapilanlar tum; eski adlar takma ad, kurulu kopyalar güncel (test)
  - 1c Buradan başla kartı, README ve TASARIM komut tablosu aynı kaynaktan; her komut haritada (test)

## Etki

Kişi hangi komutu ne zaman vereceğini ezberlemez; akışı haritadan izler. Komut sayısı 7'den 5'e iner.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27a|MOT-HRT-27a]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27b|MOT-HRT-27b]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27c|MOT-HRT-27c]], [[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-27|MOT-HRT-27]]
<!-- /yh:baglar -->
