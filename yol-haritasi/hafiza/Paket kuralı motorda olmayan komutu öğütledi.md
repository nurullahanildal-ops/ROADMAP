# Paket kuralı motorda olmayan komutu öğütledi

- Tarih: 2026-11-28

## Belirti
istek soru maddesi kapanmadı; yh ayarla X secenek hata: alan listesinde yok

## Sebep
istek.py kural metni ayarla secenek diyordu, yeniden.AYARLANABILIR secenek/oneri içermiyordu; alan da çok değerli

## Çözüm
ayarla secenek "A | B | C" hepsini değiştirir, oneri ilk seçenek olur; 2-3 seçenek denetimi

## Nasıl yakalanır
paket kuralındaki komutu testte cli ile çalıştır (test_istek)
