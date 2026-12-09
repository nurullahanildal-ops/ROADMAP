---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-CKR
kilometre: "[[FAZ 3 Ortak sözleşmeler ve çekirdek]]"
---
# FAZ 3 Ortak sözleşmeler ve çekirdek (4. parça)

- [ ] **20** Ayarlar sızıntı testi boşa geçiyor [id:: eko-ckr-20] ^eko-ckr-20
  - efor:: sonnet-medium
  - dosyalar:: tests/test_kokpit_sekmeler.py
  - sade:: gizli adresin ekrana çıkmadığını sınayan test aslında hiçbir şeyi sınamıyor
  - bulundu:: eko-ckr-9
  - oncelik:: P3
- [ ] **21** Kuyruk görünümü makine tablosunda dal yazılmamışsa genel kapsamı yok sayıyor [id:: eko-ckr-21] ^eko-ckr-21
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/operasyon.py
  - sade:: dal listesi yazılmamış makine kuyrukta her işi alır gibi görünüyor
  - bulundu:: eko-ckr-9
  - karar:: K-0749
  - oncelik:: P3
- [ ] **22** Sınıflama komutu (yh eko proje sinifla) [id:: eko-ckr-22] ^eko-ckr-22
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_eko_katalog.py
  - sade:: bir klasörün proje mi modül mü olduğu önerisi komutla görülür
  - bulundu:: eko-ckr-10b
  - karar:: K-0760
