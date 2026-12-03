---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (15. parça)

- [!] **86** Paralel güvence testi tam testte kararsız: hazırlık tutmazsa ikinci iş 'başka oturumda sürüyor' ile kalıyor [id:: mot-kos-86] ^mot-kos-86
  - efor:: sonnet-medium
  - dosyalar:: tests/test_paralel_guvence_78.py
  - sade:: Bir test tek başına geçiyor, bütün testlerle birlikte bazen kalıyor; yarışı bulup sabitle.
  - bulundu:: mot-bas-118
  - kanit:: dosya: motor/yolharitasi/esdongu.py (_bosalt: 5 kutu sıfırlama olay.Kilit altında); yük altında test_paralel_guvence_78 test 8/8 (önce 1/8); ruff temiz, mypy temiz; tam testte ilgisiz test_harita_ekran metro 1600x1000 hatası ayrı
  - bulunan:: 0/1
  - sorun:: S-0056
- [ ] **87** Eşzamanlı döngü: sürücünün [ ] geri alışı kilitsiz, işçinin bitti yazımıyla yarışıp kayboluyor [id:: mot-kos-87] ^mot-kos-87
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/esdongu.py
  - sade:: Bekleyen işin geri bırakılışı, aynı anda biten işin kaydıyla çakışıp siliniyor.
  - bulundu:: mot-kos-86
  - oncelik:: P3
- [ ] **89** Hız testi yükte kararsız: ilk dolum bitmeden hız iniyor, üçüncü yuva açılmıyor [id:: mot-kos-89] ^mot-kos-89
  - efor:: sonnet-medium
  - oncelik:: P3
  - dosyalar:: tests/test_hiz_75b.py
  - sade:: Bir hız testi makine yoğunken yanlışlıkla kalıyor; test ilk üç işin başlamasını beklemeli.
  - bulundu:: mot-kos-81
