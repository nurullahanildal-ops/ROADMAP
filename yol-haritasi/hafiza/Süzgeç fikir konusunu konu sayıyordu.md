# Süzgeç fikir konusunu konu sayıyordu

- Tarih: 2026-11-26

## Belirti
[soylendi] yh sor --kisiye … --konu fikir ile sorulan her fikir sorusu eski K-0004 kararına eşleşip CEVAP dönüyordu

## Sebep
[soylendi] suzgec.onceki_karar aynı konuyu 1.0 puan sayıyordu; fikir bir kategori, gerçek konu değil; tüm fikir soruları aynı konuya düştü

## Çözüm
[soylendi] konu fikir ise yalnız soru benzerliği kullanılır (suzgec.py onceki_karar, test_suzgec)

## Nasıl yakalanır
[soylendi] Farklı iki fikir sorusu aynı CEVAP’ı dönüyorsa kaynak karar kimliğine bak (kaynak: K-NNNN)
