# Durdur basılınca koşu yine sonraki maddeye geçti

- Tarih: 2026-11-30

## Belirti
[soylendi] Kişi Durdur'a bastı, dur isteği yazıldı; madde motor kodunu değiştirince sürücü yeni süreçte yeniden başladı ve yeni madde aldı (2026-11-30 iki kez: MOT-VRM-15, MOT-BAS-68b)

## Sebep
[soylendi] Kod değişince yeniden başlatma dur isteğine bakmıyordu; yeni süreç _sur başında işareti eski koşudan kalan sanıp siliyordu. Ayrıca duraklatma kancası her oturumu kilitliyordu, kişinin sohbeti de araç çalıştıramadı

## Çözüm
[soylendi] Dur isteği varsa yeniden başlatma yok; motor kodu değişti çıkışından sonra başlayan süreç işareti silmez. Duraklatma kancası yalnız maddeyi yürüten oturumu (YH_KOS_SURUCU ya da maddeyi başlatan session) kilitler

## Nasıl yakalanır
[soylendi] tests.test_kos: test_sur_kod_degisse_de_dur_istegi_varsa_yeniden_baslamaz, test_kod_degisip_yeniden_baslayan_surec_dur_istegini_silmez; tests.test_kanca_duraklat: test_baska_sohbet_kilitlenmez...
