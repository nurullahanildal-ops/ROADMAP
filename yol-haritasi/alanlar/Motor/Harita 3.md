---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (3. parça)

- [ ] **5d** Kokpit Devir satırı bayat: son devir kartından sonra iş kapandıysa eski /yh komutunu gösterme [id:: mot-hrt-5d] ^mot-hrt-5d
  - ust:: mot-hrt-5
  - kabul:: haritaveri._son_devir 'bayat' alanı verir (devir olayı zamanı son bitti olayından eskiyse ya da kartın Yaz satırındaki kimlik [x] ise); kokpit bayatsa 'Devir' yerine 'Sürdür: /yh <şimdiki ya da sıradaki kimlik>' yazar, eski kartı tarihiyle soluk gösterir; bayat değilse bugünkü gibi; test: bayat / taze iki durum
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/haritaveri.py, harita/kokpit.js, tests/test_haritaveri.py
  - sade:: Kokpitteki Devir satırı eski kalmasın, şu anki sürdürme komutunu göstersin
  - bulundu:: mot-hrt-4a
