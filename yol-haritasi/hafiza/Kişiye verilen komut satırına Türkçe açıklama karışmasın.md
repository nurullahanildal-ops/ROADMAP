# Kişiye verilen komut satırına Türkçe açıklama karışmasın

- Tarih: 2026-12-07

## Belirti
[soylendi] Soru metninde '-Kur ; sonra Start-ScheduledTask' yapıştırılınca PowerShell 'sonra' kelimesini komut sandı, görev başlamadı

## Sebep
[soylendi] Komut ile düz metin aynı satırda, kopyalanacak sınır belli değil

## Çözüm
[soylendi] Açıklama komuttan önce; komutlar yalnız ; ile bağlanır. yh sor bağlaçlı satırı reddeder (suzgec._komut_denetle)

## Nasıl yakalanır
[soylendi] tests/test_suzgec.py komut satırı testi
