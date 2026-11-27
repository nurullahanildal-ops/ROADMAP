---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (6. parça)

Amaç: Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek.

- [x] **33** Yazma kancası proje dışına yazmayı da reddediyor (geçici klasör) [id:: mot-kos-33] ^mot-kos-33
  - kabul:: yazma kancası yalnız proje kökü altındaki yolları reddeder; kök dışı (%TEMP%, scratchpad) geçer; test: kök içi ret, kök dışı geçer
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Gece sürücüsü çalışırken bile projenin dışındaki geçici dosyalara yazılabilmeli
  - kaynak:: [[F-0014 Sürücü yazma kuyruğu sohbet beklemez, commit yalnız maddenin dosyaları]]
  - kanit:: test: tests.test_kos 70/70 OK (yeni test_yazma_kancasi_kok_disi_gecer: kök içi + göreli ret, kök dışı geçer); ruff, mypy temiz; motor/yolharitasi/kanca.py _kok_disi
- [x] **34** Önceden cevaplama: sıradaki işlerin kişi kapıları panelde sırası gelmeden cevaplanır [id:: mot-kos-34] ^mot-kos-34
  - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
  - efor:: sonnet-medium
  - [x] **34a** Panel Sorular sıradaki işlerin kişi kapılarını ve olası sorularını öneri cevaplı listeler [id:: mot-kos-34a] ^mot-kos-34a
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Sırası gelmemiş işlerin soruları da panelde görünür.
    - efor:: sonnet-medium
    - kanit:: test: 644/644 OK (yeni test_kisiden_onden_sirasi_gelmemis_kapi, test_onden_kapi_dugmesi); ruff, mypy temiz; motor/yolharitasi/haritaveri.py _onden, harita/kokpit.js Önceden satırı
  - [x] **34b** Ön cevap süzgece yazılır; sırası gelince süzgeç CEVAP verir, madde beklemeye düşmez [id:: mot-kos-34b] ^mot-kos-34b
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Önceden verilen cevap sırası gelince kullanılır.
    - efor:: sonnet-medium
    - kanit:: test: 646/646 OK (yeni test_onden_cevap_suzgec_cevap_verir_kapi_acilir, test_onden_ret_kapiyi_acmaz); ruff, mypy temiz; suzgec.onden_yaz/onden_uygula, yh cevap --onden, kos.py sonraki başında onden_uygula, panel Önceden düğmesi tur=onden
  - [x] **34c** Cevaptan sonra madde değiştiyse ön cevap bayat sayılır, yeniden sorulur [id:: mot-kos-34c] ^mot-kos-34c
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Madde değişirse eski cevap yeniden sorulur.
    - efor:: sonnet-medium
    - kanit:: suzgec.madde_imza/onden_bayat: ön cevap karara imza yazılır; madde değişince onceki_karar ve onden_uygula atlar, yeniden sorulur. test_suzgec yeni test; 647 test OK, ruff+mypy temiz
- [ ] **35** Soruda atla, sür, cevapla geri ekle [id:: mot-kos-35] ^mot-kos-35
  - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
  - efor:: sonnet-medium
  - [x] **35a** Sohbet koşusu soruda ve kişi kapısında durmaz; askiya_al yalnız yürüyen maddeyi korur [id:: mot-kos-35a] ^mot-kos-35a
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Koşu soru gelince durmaz, başka işe geçer.
    - efor:: sonnet-medium
    - kanit:: test 647/647
  - [x] **35b** Kişi sorusu en az 2 seçenek ve öneri taşır (işçi sorusu, kapı sorusu) [id:: mot-kos-35b] ^mot-kos-35b
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Her soru panelde önerilen cevapla durur.
    - efor:: sonnet-medium
    - kanit:: test 648/648 · dosya: tests/test_suzgec.py
  - [x] **35c** Panel Sorular her sorunun altında atlanan bağlı maddeleri gösterir [id:: mot-kos-35c] ^mot-kos-35c
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Panel hangi işlerin bu soruyu beklediğini gösterir.
    - efor:: sonnet-medium
    - kanit:: test 666 (ek 2: tests/test_haritaveri.py, tests/test_harita_cevap.py) · ruff, mypy temiz · dosya: motor/yolharitasi/sira.py, motor/yolharitasi/haritaveri.py, harita/kokpit.js
  - [x] **35d** Cevaplanan madde ve bağlıları sıranın önüne girer [id:: mot-kos-35d] ^mot-kos-35d
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Cevaplanan iş sıranın başına geçer.
    - efor:: sonnet-medium
    - kanit:: test 668/668 OK (yeni test_cevaplanan_madde_one_girer, test_onden_cevap_one_cekmez) · ruff, mypy temiz · dosya: motor/yolharitasi/sira.py, tests/test_sira.py
  - [ ] **35e** Hazır iş bitince sürücü ve sohbet koşusu durur; DUR metni bekleyen soru ve atlanan madde sayısını verir [id:: mot-kos-35e] ^mot-kos-35e
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: İş kalmayınca koşu durur ve kaç sorunun beklediğini söyler.
    - efor:: sonnet-medium
  - [ ] **35f** Uçtan uca test: soru, atla, başka madde biter, cevap, öne girer, bağlı açılır [id:: mot-kos-35f] ^mot-kos-35f
    - kaynak:: [[F-0016 Soruları önceden cevapla sıradaki işlerin kişi kapıları ve olası]]
    - sade:: Bütün döngü tek testte denenir.
    - efor:: sonnet-medium
