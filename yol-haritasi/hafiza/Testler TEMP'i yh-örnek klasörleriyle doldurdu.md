# Testler TEMP'i yh-örnek klasörleriyle doldurdu

- Tarih: 2026-12-05

## Belirti
TEMP'te 80.860 yh-örnek-* klasörü, ~3 milyon dosya; disk doluyor, elle silmek saatler sürüyor (2026-12-05)

## Sebep
git nesne dosyaları salt okunur; Windows'ta rmtree(ignore_errors=True) silemez ve hatayı yutar

## Çözüm
geçici klasör temizliği yolharitasi.dosya.gecici_sil ile (salt okunuru açıp siler); testler ve motor buna geçti

## Nasıl yakalanır
tam takımı ayrı boş bir TEMP ile koş; bitince içinde klasör kalmamalı
