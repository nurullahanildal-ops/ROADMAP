---
tur: alan
kategori: "[[Motor]]"
kod: MOT-SRG
---
# Sorgu (5. parça)

- [x] **26** Sorgu kapanış engeli: düzeltme alıntılanan satırın dışındaysa madde kapanamıyor [id:: mot-srg-26] ^mot-srg-26
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py,tests/test_sorgu_uygula.py
  - sade:: Hata aynı dosyada başka satırda düzeltilince motor işi kapattırmıyor; kapanabilsin.
  - kuyruk:: sonra
  - bulundu:: eko-ckr-23
  - karar:: K-0833
  - oncelik:: P3
  - kanit:: test 2557/2557 (13 atlandı; pakete bağlı 289 dosya) · ruff/mypy temiz · dosya: motor/yolharitasi/sorgu_uygula.py · dosya: tests/test_sorgu_uygula.py · aynı dosyanın başka satırındaki düzeltme artık satırı gösteren kanıtla kapanır; eksik ya da sahte kanıt reddedilir
- [x] **27** Boşluklu not yolunda 'düzeltme: yol:satır' kanıtı tanınmıyor [id:: mot-srg-27] ^mot-srg-27
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py,tests/test_teslim_kapsam_dog7.py
  - sade:: Adında boşluk olan notta yapılan düzeltme kanıt olarak kabul edilir
  - kuyruk:: sonra
  - bulundu:: eko-dog-7
  - karar:: K-0885
  - kanit:: test 17/17 tests/test_teslim_kapsam_dog7.py + tests/test_sorgu_uygula.py · dosya: motor/yolharitasi/sorgu_uygula.py · dosya: tests/test_teslim_kapsam_dog7.py · ruff/mypy temiz · geniş liste 2591 test, tek hata yeni testin eski hali, düzeltildi
