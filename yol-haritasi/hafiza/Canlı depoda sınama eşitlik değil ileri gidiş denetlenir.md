# Canlı depoda sınama: eşitlik değil ileri gidiş denetlenir

- Tarih: 2026-12-09

## Belirti
Katılım kapısı gece koşusu sürerken kaldı: HEAD, origin/main ya da harita dosyası sınama sırasında değişti

## Sebep
Sınama, öncesi ve sonrası birebir aynı olsun istiyordu; bekçi ve koşu aynı depoya yazıp commit atıyor

## Çözüm
Yalnız sınamanın bozabileceği şeyi denetle: ileri gidiş (merge-base --is-ancestor), birleşme izi, sınama commit'inin ana dala girmemesi; taze commit gerisi (15 dk) geride sayılmaz

## Nasıl yakalanır
Testte sınama ortasında başka klondan commit/itme yap; kapı geçmeli
