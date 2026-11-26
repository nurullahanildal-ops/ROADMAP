# Alt ajan iç içe Agent çağrısı kanca yüzünden auto modda düşer

- Tarih: 2026-11-26

## Belirti
alt ajanın Agent çağrısı: a hook changed this call's input after auto mode reviewed it

## Sebep
context-mode kancası Agent istemine blok ekliyor; sınıflandırıcı değişen girdiyi onaylamıyor

## Çözüm
zincir tek düzey: yalnız orkestratör alt ajan başlatır; ana sohbette aynı girdiyi bir kez yeniden gönder

## Nasıl yakalanır
reference/kos.md deney tablosu
