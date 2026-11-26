# Süzgeç fikir konusunu konu sayıyordu

- Tarih: 2026-11-26

## Belirti
yh sor --kisiye … --konu fikir ile sorulan her fikir sorusu eski K-0004 kararına eşleşip CEVAP dönüyordu

## Sebep
suzgec.onceki_karar aynı konuyu 1.0 puan sayıyordu; fikir bir kategori, gerçek konu değil; tüm fikir soruları aynı konuya düştü

## Çözüm
konu fikir ise yalnız soru benzerliği kullanılır (suzgec.py onceki_karar, test_suzgec)

## Nasıl yakalanır
Farklı iki fikir sorusu aynı CEVAP’ı dönüyorsa kaynak karar kimliğine bak (kaynak: K-NNNN)
