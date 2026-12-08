---
tur: sorun
id: S-0143
madde: eko-ktl-2b
sorun_turu: engel
durum: kapali
tarih: 2026-12-08
sinif: hata
cozum: eko-ktl-6
kapanis: 2026-12-08
---
# S-0143 yh kos teşhis (hata): K-0543'te kişi "ana oturum SSH ile laptopta yürütsün" dedi ama sürücü bu kararı görmüyor, maddeyi 

- Madde: [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2b|EKO-KTL-2b]]
- Belirti: teşhis: hata · K-0543'te kişi "ana oturum SSH ile laptopta yürütsün" dedi ama sürücü bu kararı görmüyor, maddeyi yine alt ajana veriyor. Alt ajanın ağ, SSH, commit ve push yetkisi yok, bu yüzden iki deneme de kapanamadı. Sebep: maddeyi ana oturuma yönlendiren denetim (`ssh_gerekir`) yalnız başlığa ve `kabul::` satırına bakıyor. 2b'de `kabul::` da `oturum:: elle` de yok, karar cevabını da okumuyor. Çözüm: SSH isteyen bir karar uygulanınca maddeye `oturum:: elle` yazılsın ya da `ssh_gerekir` karar cevabını da okusun. Bu düzeltme ayrı bir madde olarak açılmalı. Düzeltme gelene kadar 2b ana oturum

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-2b|EKO-KTL-2b]], [[FAZ 2 Laptop katılım kapısı — Laptop ortak depo ve görev ağacına bağlanır#^eko-ktl-6|EKO-KTL-6]]
<!-- /yh:baglar -->
