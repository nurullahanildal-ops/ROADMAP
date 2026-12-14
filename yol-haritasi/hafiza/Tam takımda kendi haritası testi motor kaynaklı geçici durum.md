# Tam takımda kendi haritası testi motor kaynaklı geçici durumdan da düşer

- Tarih: 2026-12-05

## Belirti
[soylendi] test_kendi_haritasi_temiz yalnız tam takım kopyasında düştü, sonra geçti: üst madde [x] ama açık çocuğu var

## Sebep
[soylendi] alt madde bitince üst kendiliğinden kapandı; canlı çakışmayla alt yeniden açılınca üst [x] kaldı ve o ara commit alındı

## Çözüm
[soylendi] kırık sha'yı git archive ile ayrı klasöre aç, dogrula hatalarını orada yazdır; kök düzeltme motorda üstü geri açmak

## Nasıl yakalanır
[soylendi] python -c ile hatalar(dogrula(yukle(KOK))) kırık sha kopyasında
