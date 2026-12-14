# Paket kuralı motorda olmayan komutu öğütledi

- Tarih: 2026-11-28

## Belirti
[soylendi] istek soru maddesi kapanmadı; yh ayarla X secenek hata: alan listesinde yok

## Sebep
[soylendi] istek.py kural metni ayarla secenek diyordu, yeniden.AYARLANABILIR secenek/oneri içermiyordu; alan da çok değerli

## Çözüm
[soylendi] ayarla secenek "A | B | C" hepsini değiştirir, oneri ilk seçenek olur; 2-3 seçenek denetimi

## Nasıl yakalanır
[soylendi] paket kuralındaki komutu testte cli ile çalıştır (test_istek)
