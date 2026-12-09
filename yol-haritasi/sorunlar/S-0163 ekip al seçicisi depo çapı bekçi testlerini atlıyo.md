---
tur: sorun
id: S-0163
madde: mot-ekp-17
sorun_turu: hata
durum: kapali
tarih: 2026-12-09
cozum: mot-ekp-22
kapanis: 2026-12-09
---
# S-0163 ekip al seçicisi depo çapı bekçi testlerini atlıyor

- Madde: [[Ekip kipi 2 — İkinci makine (laptop) ya da başka geliştirici GitHub deposunu#^mot-ekp-17|MOT-EKP-17]]
- Belirti: sina etkilenen kipinde yalnız import bağıyla test seçiliyor; tests/test_altsurec_kodlama gibi bütün tests/ klasörünü tarayan bekçi seçilmiyor. 2026-12-09 eko-ckr-6d dalı 3 testle geçti aldı, bekçi birleşik ağaçta düşecekti; her_zaman listesi gerekli
- Kanıt: motor/yolharitasi/ekip_kos.py:556

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Ekip kipi — her makine bağımsız geliştirici#^mot-ekp-22|MOT-EKP-22]]
<!-- /yh:baglar -->
