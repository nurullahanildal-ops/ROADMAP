---
tur: karar
id: K-0323
kapsam: proje
kaynak: kisi
tarih: 2026-12-05
konu: ekip uzak başlatma ve iş alma sırası
uygulandi: 2026-12-05
---
# K-0323 Ekip kipinde makineden makineye koşu nasıl başlatılsın, iş alma sırası nasıl olsun?

- Soru: Ekip kipinde makineden makineye koşu nasıl başlatılsın, iş alma sırası nasıl olsun?
- Cevap: Panel düğmesi (Laptopta başlat / Ana bilgisayarda başlat) GitHub'a refs/yh/istek/<makine> isteği iter; her makinede dakikada bir yh-ekip-dinle görevi isteği tüketir, koşuyu kos devret ile başlatır, nabzını refs/yh/nabiz/<makine> ile yayar. Makineler aynı ağda olmak zorunda değil; istek yalnız kip taşır, komut taşımaz. İş alma: madde sahipliğine ek olarak sıra zinciri (aynı üst madde ya da ust:: alanı) ve geçişli bağımlılık başka makineye kapanır; sahip makine önce kendi zincirini sürdürür, P0 öne geçer. Ekip kipinde gece dalı açılmaz; ana biten işi main'e commit'leyip uzakla birleştirerek iter (K-0322). Kişi isteği 2026-12-05; K-0321'deki 'Laptopta başlat düğmesini sil' maddesini değiştirir: düğme kalır, işlevi ekip isteği olur.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Ekip kipi — her makine GitHub klonundan bağımsız geliştirici — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-9|MOT-EKP-9]]
- Kararlar: [[K-0299 SSH uzak yuva ölü kodu ne kadar temizlensin]], [[K-0321 İkinci bilgisayar hangi yolla kullanılsın]]
<!-- /yh:baglar -->
