---
tur: karar
id: K-0299
kapsam: proje
kaynak: kisi
tarih: 2026-12-05
konu: fikir
---
# K-0299 SSH uzak yuva ölü kodu ne kadar temizlensin?

- Soru: SSH uzak yuva ölü kodu ne kadar temizlensin?
- Cevap: Tüm ssh yolu silinir: uzak_yuva, uzak_ssh, uzak, uzak_kapi, makine ssh kısmı, panel Laptopta başlat, testleri; 117a-d, 120, MOT-BAS-157/158 iptal
- Daraltıldı: [[K-0321 İkinci bilgisayar hangi yolla kullanılsın]] (kişi, 2026-12-05). yh uzak, uzak_ssh, uzak_kapi ve MOT-KOS-119 tam takım uzak kalır; yalnız SSH ajan yuvası (uzak_yuva, panel Laptopta başlat, ilgili testler) silinir. Bu dosyaları ölü kod sayıp silme (sorgu S-82e3d1, K-0401).
- Değiştirildi: [[K-0323 Ekip kipinde makineden makineye koşu nasıl başlatılsın|K-0323]]. Panel 'Laptopta başlat' düğmesi silinmez; işlevi ekip isteği göndermek (kişi, 2026-12-08, sorgu K-0485).
