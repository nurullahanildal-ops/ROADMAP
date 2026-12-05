---
tur: sorun
id: S-0079
madde: mot-prj-1b
sorun_turu: hata
durum: kapali
tarih: 2026-12-05
cozum: mot-prj-14
kapanis: 2026-12-05
---
# S-0079 Koşu yazma sınırını konu dışı dosyalarla kendiliğinden genişletiyor

- Madde: [[Çok proje#^mot-prj-1b|MOT-PRJ-1b]]
- Belirti: MOT-PRJ-1b (proje tarama) kapanışında kos_genislet 37 dosyayı maddeye yazdı: tests/__init__.py, test_amac.py ... gecici_sil değişikliği, maddenin konusu değil
- Kanıt: olaylar.jsonl 2026-12-05T02:46:06 kos_genislet mot-prj-1b; git diff --stat 37 dosya 102+/60-

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Çok proje#^mot-prj-14|MOT-PRJ-14]]
<!-- /yh:baglar -->
