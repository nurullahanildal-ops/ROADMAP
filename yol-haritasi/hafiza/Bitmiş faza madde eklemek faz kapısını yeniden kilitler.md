# Bitmiş faza madde eklemek faz kapısını yeniden kilitler

- Tarih: 2026-12-10

## Belirti
[soylendi] yh bitti / basla: 'faz kapısı: FAZ 1 ... bitmedi (39 / 40)'; az önce eklenen madde kapalı fazı açtı

## Sebep
[soylendi] yh ekle EKO-GIT konu olarak doğru ama alan kodu kapanmış FAZ 1'e düşer

## Çözüm
[soylendi] Bulunan işi o an çalışılan fazın alanına ekle (EKO-DSK); yanlış eklendiyse yh iptal + doğru alana yeniden ekle

## Nasıl yakalanır
[soylendi] yh ekle öncesi: alanın kilometresi bitmiş mi (yh sor ilerleme)?
