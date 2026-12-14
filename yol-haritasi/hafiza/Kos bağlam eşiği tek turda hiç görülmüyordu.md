# Kos bağlam eşiği tek turda hiç görülmüyordu

- Tarih: 2026-11-26

## Belirti
[soylendi] /yh-kos %70'te devretmiyor; taze sohbet başka oturumun baglam.json'u yüzünden hemen DEVRET alıyor

## Sebep
[soylendi] baglam.json yalnız Stop kancasında (tur sonu) yazılıyor; kos zinciri tek turda koşar, değer koşu boyunca bayat; okuma oturum kimliğine bakmıyordu

## Çözüm
[soylendi] kos sonraki CLAUDE_CODE_SESSION_ID ile ~/.claude/projects/<kök>/<oturum>.jsonl son usage token toplamını okur (/[kos] baglam_token); baglam.json yalnız aynı oturumunsa; sürücü alt oturumları yazmaz

## Nasıl yakalanır
[soylendi] yh kos durum yüzdesi /context ile uyuşmuyorsa; testler gerçek oturumu okumasın diye KasaTesti CLAUDE_CODE_SESSION_ID'yi boşaltır
