# Harita koşuda eski kalıyor

- Tarih: 2026-11-29

## Belirti
Koşu maddeyi commit'leyip durdu; panel eski sırayı ve 'çalışıyor' gösterdi

## Sebep
Commit ve kos_sur_bitti durum değişikliği değil, ag tüketicisi uret çalıştırmıyor; ayrıca yalnız bakış sonraki(baslat=False) her bekçi turunda kos_canli.json yazıyordu

## Çözüm
Sürücü tur sonu ve bitişte gorunum_yenile; canlı kayıt yalnız baslat iken; panelde Yenile düğmesi yh uret çalıştırır

## Nasıl yakalanır
harita.json zamanı son olaylar.jsonl kaydından eskiyse ya da koşu yokken kos_canli.json varsa
