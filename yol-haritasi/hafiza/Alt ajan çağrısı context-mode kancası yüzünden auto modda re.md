# Alt ajan çağrısı context-mode kancası yüzünden auto modda reddediliyor

- Tarih: 2026-11-27

## Belirti
[soylendi] Agent çağrısı 'a hook changed this call's input' ile reddedilir; aynı girdiyle ikinci çağrı gerekir

## Sebep
[soylendi] context-mode kancası alt ajan istemine <context_window_protection> bloğu ekliyor; auto mod incelemesi değişmiş girdiyi kapsamıyor

## Çözüm
[soylendi] Bloğu isteme önceden koy: kanca girdiyi değiştirmez, ilk çağrı geçer (yh-ornek zinciri 6/6). Bedeli: madde başına ana sohbete yaklaşık 4 KB

## Nasıl yakalanır
[soylendi] kos zincirinde ilk Agent çağrısı reddi; MOT-KOS-28
