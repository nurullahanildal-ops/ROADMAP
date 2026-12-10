---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-DSK
kilometre: "[[FAZ 6 C diski ve fiziksel düzen]]"
---
# FAZ 6 C diski ve fiziksel düzen (3. parça)

- [x] **20** Yedeksiz depoları Gitea'ya it ve git bundle yedeği al [id:: eko-dsk-20] ^eko-dsk-20
  - efor:: sonnet-medium
  - oncelik:: P0
  - kisi:: onay
  - dosyalar:: yol-haritasi/rapor/
  - sade:: Uzak kopyası olmayan proje geçmişleri ortak Git sunucusuna ve yedek dosyasına alınır
  - kuyruk:: sonra
  - bulundu:: eko-dsk-17
  - karar:: K-0797
  - onay:: kişi 2026-12-10: 'Yedeği al' (Gitea push + bundle sorusuna cevap, sohbet)
  - kanit:: ölçüm: 10 depo Gitea'da özel depo, dallar yerel ile eşit; 10 bundle git bundle verify tamam; FiveM LFS 56 nesne zip sha256 eşit; kişi: 2026-12-10 'Yedeği al'; dosya: yol-haritasi/rapor/yedeksiz-depolar-yedegi.md
  - bulunan:: 0/1
- [ ] **21** Taşıma yedeği kopyalarını sil, manifestler kalsın (19 GB) [id:: eko-dsk-21] [dependsOn:: eko-dsk-20] ^eko-dsk-21
  - efor:: sonnet-low
  - oncelik:: P1
  - kisi:: onay
  - dosyalar:: yol-haritasi/rapor/
  - sade:: Karantinayla aynı olan fazla yedek kopyalar silinir, disk açılır
  - kuyruk:: sonra
  - bulundu:: eko-dsk-17
  - karar:: K-0799
- [ ] **22** FAZ 6 kapanış denetimi: geri alma denemesi, eski yol taraması [id:: eko-dsk-22] [dependsOn:: eko-dsk-3d, eko-dsk-4a, eko-dsk-14, eko-dsk-15] ^eko-dsk-22
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: yol-haritasi/rapor/
  - sade:: Taşıma bitince her şeyin yeni yerden çalıştığı ve geri dönülebildiği sınanır
  - kuyruk:: sonra
  - bulundu:: eko-dsk-17
  - karar:: K-0801
- [ ] **23** Gitea'da LFS sunucusunu aç, FiveM-Dev LFS nesnelerini it [id:: eko-dsk-23] ^eko-dsk-23
  - efor:: sonnet-low
  - oncelik:: P2
  - kisi:: onay
  - dosyalar:: yol-haritasi/rapor/
  - sade:: Büyük dosya eklentisi olan depo da ortak Git sunucusunda tam yedeklenir
  - kuyruk:: sonra
  - bulundu:: eko-dsk-20
  - karar:: K-0805
- [ ] **24** İnceleme kopyasını (REVIEW-EXPORT) 90-YEDEKLER altına taşı [id:: eko-dsk-24] ^eko-dsk-24
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/rapor/
  - sade:: C kökündeki inceleme kopyası kişi onayıyla düzenli klasöre taşınır
  - kuyruk:: sonra
  - bulundu:: eko-dsk-3e
  - karar:: K-0807
