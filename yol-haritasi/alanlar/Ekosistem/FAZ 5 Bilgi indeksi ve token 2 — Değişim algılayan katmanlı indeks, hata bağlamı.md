---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-IDX
kilometre: "[[FAZ 5 Bilgi indeksi ve token]]"
---
# FAZ 5 Bilgi indeksi ve token (2. parça)

- [ ] **4b** İndeks sonu noktalı adı komşu dosyanın içeriğiyle kaydediyor [id:: eko-idx-4b] ^eko-idx-4b
  - ust:: eko-idx-4
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/indeks.py,tests/test_eko_indeks_buyuk.py
  - sade:: Sonu noktalı dosya, aynı adlı komşusunun içeriğiyle kaydedilmesin
  - kuyruk:: sonra
  - bulundu:: eko-idx-4a
  - oncelik:: P3
- [x] **8** Üç taban görevini indeksle yeni oturumlarda yinele [id:: eko-idx-8] [dependsOn:: eko-idx-9, eko-idx-10] ^eko-idx-8
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/rapor/eko-idx-5a-hazirlik.md
  - sade:: Okuma azalıyor mu diye aynı üç iş yeni oturumlarda baştan yapılsın
  - kuyruk:: sonra
  - bulundu:: eko-idx-5a
  - karar:: K-0907
  - oncelik:: P0
  - sorun:: S-0239
  - bulunan:: 1/1
  - sorun:: S-0241
  - surucu:: eko yinele yol-haritasi/rapor/eko-idx-1b-taban.json yol-haritasi/rapor/eko-idx-5a-hazirlik.md
  - kanit:: ölçüm: 3 oturum, 35 okuma çağrısı, 104399 bayt (taban 36 çağrı, 109920 bayt; −%5); yöntem taban oturumlarında birebir doğrulandı · dosya: yol-haritasi/rapor/eko-idx-5a-hazirlik.md
- [x] **9** Üç taban görevini eski kopyada yeni oturum olarak başlatan sürücü komutu [id:: eko-idx-9] ^eko-idx-9
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/yineleme.py,tests/test_eko_yineleme.py,motor/yolharitasi/cli.py,yol-haritasi/rapor/eko-idx-5a-hazirlik.md
  - sade:: Okuma ölçümü için üç eski iş elle uğraşmadan yeni oturumlarda baştan koşulabilsin
  - kuyruk:: sonra
  - bulundu:: eko-idx-8
  - karar:: K-0909
  - oncelik:: P3
  - kanit:: test 1546 koşu, tek hata (encoding) düzeltildi; sonra test 6/6 tests.test_eko_yineleme tests.test_altsurec_kodlama · ruff/mypy temiz · --kuru üç görevi doğruladı, gerçek oturum başlatılmadı · dosya: motor/yolharitasi/eko/yineleme.py, tests/test_eko_yineleme.py, motor/yolharitasi/cli.py, yol-haritasi/rapor/eko-idx-5a-hazirlik.md
- [ ] **11** İndeksi okuma akışına sok ve yeniden ölç [id:: eko-idx-11] ^eko-idx-11
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/baglam.py,motor/yolharitasi/eko/indeks.py
  - sade:: Ajanlar indeksi bir kez kullanıp bırakıyor; sonuç işe girsin, sonra yeniden ölçülsün
  - kuyruk:: sonra
  - bulundu:: eko-idx-5a
  - karar:: K-0913
