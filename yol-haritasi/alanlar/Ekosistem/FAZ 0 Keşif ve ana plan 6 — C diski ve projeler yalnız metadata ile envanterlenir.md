---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan (6. parça)

- [x] **53** Önlem: Uzağa giden özete yeni alan öntanımlı boş [id:: eko-ksf-53] ^eko-ksf-53
  - oncelik:: P1
  - ders:: Uzağa giden özete yeni alan öntanımlı boş
  - kaynak:: ders Uzağa giden özete yeni alan öntanımlı boş
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
  - kanit:: nabız ajan özeti yalnız NABIZ_AJAN_ALANLARI taşır, yeni alan öntanımlı gitmez; dosya: motor/yolharitasi/operasyon.py, tests/test_ajan_cikti.py; test 46/46, ruff temiz, mypy 184 dosya temiz
- [x] **54** Önlem: Junction denetimi stat ile yapılırsa bağ görünmez [id:: eko-ksf-54] ^eko-ksf-54
  - oncelik:: P1
  - ders:: Junction denetimi stat ile yapılırsa bağ görünmez
  - kaynak:: ders Junction denetimi stat ile yapılırsa bağ görünmez
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
  - kanit:: dosya: motor/yolharitasi/envanter.py (_junction_mi lstat + mount point etiketi); tests/test_envanter.py::test_junction_atlanir mklink /J; test 49/49; ruff temiz; mypy 185 dosya temiz
  - bulunan:: 1/1
- [x] **55** Önlem: keşif ve kopya taraması junction'ı izlemesin [id:: eko-ksf-55] ^eko-ksf-55
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kesif.py,motor/yolharitasi/toplama_kopya.py
  - sade:: Klasör taramaları Windows bağlantı klasörlerine girip kök dışına çıkmasın.
  - kuyruk:: sonra
  - bulundu:: eko-ksf-54
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
  - oncelik:: P3
  - kanit:: dosya: motor/yolharitasi/kesif.py, motor/yolharitasi/toplama_kopya.py (_junction_mi ile bağ klasörleri atlanır); tests/test_toplama_kopya.py::test_junction_izlenmez mklink /J; test 519/519 (1 atlandı); ruff temiz; mypy 185 dosya temiz
  - bulunan:: 1/1
- [x] **56** Önlem: proje profili taraması da junction'ı izlemesin [id:: eko-ksf-56] ^eko-ksf-56
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/katman.py,motor/yolharitasi/kesif.py
  - sade:: Proje türünü tanıyan tarama da Windows bağlantı klasörlerinden kök dışına çıkmasın.
  - kuyruk:: sonra
  - bulundu:: eko-ksf-55
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
  - karar:: K-0873
  - oncelik:: P3
  - kanit:: py -3.12 -m unittest (paket listesi + katman_junction, toplama_kopya, kesif_plan, envanter): Ran 3269, OK (skipped=13); satır bölme sonrası test_katman_junction+kesif_plan+toplama_kopya 18/18 OK; ruff temiz; mypy 185 dosya temiz; dosya: tests/test_katman_junction.py
- [x] **57** Önlem: Dizin sınırı ek satır eklenmeden ölçülürse aşılır [id:: eko-ksf-57] ^eko-ksf-57
  - oncelik:: P1
  - ders:: Dizin sınırı ek satır eklenmeden ölçülürse aşılır
  - kaynak:: ders Dizin sınırı ek satır eklenmeden ölçülürse aşılır
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
  - kanit:: önlem commit 161468cd içinde: motor/yolharitasi/bilgi.py indeks_yaz boyutu not yerindeyken ölçer, tests/test_ders_indeks_arsiv.py test 4/4 OK; ölçüm: aynı test düzeltme öncesi bilgi.py ile 2046 > 2000 bayt KIRIK
- [ ] **58** Önlem: Taşınan depoda eski klasörden yazılmaz [id:: eko-ksf-58] ^eko-ksf-58
  - oncelik:: P1
  - ders:: Taşınan depoda eski klasörden yazılmaz
  - kaynak:: ders Taşınan depoda eski klasörden yazılmaz
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kilometre:: [[FAZ 4 Ortak beyin ve beceriler]]
