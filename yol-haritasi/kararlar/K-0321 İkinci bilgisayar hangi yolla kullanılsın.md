---
tur: karar
id: K-0321
kapsam: proje
kaynak: kisi
tarih: 2026-12-05
dugum: mot-ekp-5
konu: fikir
uygulandi: 2026-12-07
---
# K-0321 İkinci bilgisayar hangi yolla kullanılsın; K-0299'daki tam SSH silme geçerli mi?

- Soru: İkinci bilgisayar hangi yolla kullanılsın; K-0299'daki tam SSH silme geçerli mi?
- Cevap: Ekip kipi ana yol (kendi klonu, kendi hesabı, git ref + PR). yh uzak ve MOT-KOS-119 tam takım uzak kalır; yalnız SSH ajan yuvası (uzak_yuva, panel Laptopta başlat, ilgili testler) silinir. K-0299'u daraltır (kişi, 2026-12-05)
- Değiştirildi: [[K-0323 Ekip kipinde makineden makineye koşu nasıl başlatılsın|K-0323]]. Panel 'Laptopta başlat' düğmesi silinmez; işlevi ekip isteği göndermek (refs/yh/istek). Düğmeyi ölü kod sayıp silme (kişi, 2026-12-08, sorgu K-0485).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-5|MOT-EKP-5]]
- Kararlar: [[K-0299 SSH uzak yuva ölü kodu ne kadar temizlensin]]
<!-- /yh:baglar -->
