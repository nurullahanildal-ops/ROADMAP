# Plan metnine sızan özel ad bütün maddeleri kapatmaz

- Tarih: 2026-11-27

## Belirti
[soylendi] yh bitti 'testler geçmemiş: 214/216' ile reddeder; madde kodu doğru, kırmızı test_bekci + test_kasa_temiz

## Sebep
[soylendi] Plan notuna (kabul::) gerçek hesap dizin adı yazıldı; sonraki madde kanıtı o adı alıntılayıp olay günlüğüne de taşıdı. Bekçi kasayı tarar, her madde kapanışı tam takımı ister

## Çözüm
[soylendi] Plan / kanıt metninde gerçek dizin adı yerine genel ad (~/.claude-ikinci); sızanı not + olaylar.jsonl'da genel metinle değiştir

## Nasıl yakalanır
[soylendi] Kapanış reddinde düşen test maddeyle ilgisizse önce bekçi çıktısını oku; kanıtta yasak adı alıntılama
