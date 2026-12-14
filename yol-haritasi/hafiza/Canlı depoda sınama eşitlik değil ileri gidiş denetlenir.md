# Canlı depoda sınama: eşitlik değil ileri gidiş denetlenir

- Tarih: 2026-12-09

## Belirti
[soylendi] Katılım kapısı gece koşusu sürerken kaldı: HEAD, origin/main ya da harita dosyası sınama sırasında değişti

## Sebep
[soylendi] Sınama, öncesi ve sonrası birebir aynı olsun istiyordu; bekçi ve koşu aynı depoya yazıp commit atıyor

## Çözüm
[soylendi] Yalnız sınamanın bozabileceği şeyi denetle: ileri gidiş (merge-base --is-ancestor), birleşme izi, sınama commit'inin ana dala girmemesi; taze commit gerisi (15 dk) geride sayılmaz

## Nasıl yakalanır
[soylendi] Testte sınama ortasında başka klondan commit/itme yap; kapı geçmeli
