---
tur: sorun
id: S-0070
madde: mot-srg-20
sorun_turu: engel
durum: kapali
tarih: 2026-12-03
sinif: hata
cozum: mot-srg-21
kapanis: 2026-12-03
---
# S-0070 yh kos teşhis (hata): İş bitmiş durumda: 5 test geçiyor, beklenen-hata işareti kalkmış. Eksik tek satır cli.py:922'de `o

- Madde: [[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-20|MOT-SRG-20]]
- Belirti: teşhis: hata · İş bitmiş durumda: 5 test geçiyor, beklenen-hata işareti kalkmış. Eksik tek satır cli.py:922'de `olay.oku` yerine `teshis.oku` olmalı. K-0251 bu değişikliği onayladı ama motor onayı maddenin dosya listesine eklemiyor. Liste dışı yazma da daha baştan reddediliyor, bu yüzden otomatik sınır genişletme hiç tetiklenmiyor ve her deneme aynı yere takılıyor. Ayrı çözüm maddesi gerekir: onaylı karar dosya listesini genişletsin. Bu madde için en kısa yol cli.py'yi maddenin dosya listesine eklemek ya da satırı elle düzeltip `yh bitti` ile kapatmak. · denemeler: Elle yapabilirsin ya da izin

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu 4 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-20|MOT-SRG-20]], [[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-21|MOT-SRG-21]]
<!-- /yh:baglar -->
