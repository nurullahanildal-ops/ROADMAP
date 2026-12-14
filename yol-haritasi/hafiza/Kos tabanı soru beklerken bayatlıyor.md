# Kos tabanı soru beklerken bayatlıyor

- Tarih: 2026-11-26

## Belirti
[soylendi] Soru cevaplanıp madde sürünce kaydet yazma sınırı ihlali verir, TEKRAR sonra DUR

## Sebep
[soylendi] kos_taban.json madde ilk başladığında alınır, [?] beklerken silinmezdi; aradaki başka iş madde işi sayıldı

## Çözüm
[soylendi] kaydet soru dalında tabanı siler; madde yeniden sürünce taze taban alınır. Ayrıca maddenin x.py'sinin mevcut test_x.py'si serbest
