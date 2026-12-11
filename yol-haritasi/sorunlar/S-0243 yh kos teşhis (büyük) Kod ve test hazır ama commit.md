---
tur: sorun
id: S-0243
madde: eko-idx-12
sorun_turu: engel
durum: kapali
tarih: 2026-12-11
sinif: buyuk
kapanis: 2026-12-11
---
# S-0243 yh kos teşhis (büyük): Kod ve test hazır ama commit'lenmedi. Sürücü motor kodunu yalnız commit'li hâlinden yüklüyor. Bu 

- Madde: [[FAZ 5 Bilgi indeksi ve token 2 — Değişim algılayan katmanlı indeks, hata bağlamı#^eko-idx-12|EKO-IDX-12]]
- Belirti: teşhis: büyük · Kod ve test hazır ama commit'lenmedi. Sürücü motor kodunu yalnız commit'li hâlinden yüklüyor. Bu yüzden `surucu::` komutu eski yineleme koduyla koşar: eski kod üç eski kaydı zaten ölçülmüş sayar, yeni oturum açmaz, isteme indeks satırı da girmez. Kod ancak madde kapanınca commit'leniyor. Ölçüm de maddenin kapanması için gerekiyor. Bu kısır döngü madde ikiye bölünmeden çözülmez: (a) istem kodu ve test kapanıp commit'lensin, (b) üç oturumun yeniden ölçümü ayrı madde olsun ve `surucu::` alanını o taşısın. · denemeler: durum: kapanmadı · üç ölçüm oturumu koşulmadı: maddeye `surucu:

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 5 Bilgi indeksi ve token 2 — Değişim algılayan katmanlı indeks, hata bağlamı#^eko-idx-12|EKO-IDX-12]]
<!-- /yh:baglar -->
