---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BEY
---
# Beyin ve devir (4. parça)

- [x] **20** Devir kartı 'Biten yok' diyor; oturumda yarım hat adımları kapanmışken [id:: mot-bey-20] ^mot-bey-20
  - kabul:: yarım hat adımı kapanan oturumda Biten satırı o adımları sayar; testle
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/devir.py,tests/test_devir.py
  - sade:: Devir kartı bu oturumda biten hat adımlarını da 'biten' diye göstersin.
  - bulundu:: yay-her-12
  - oncelik:: P3
  - kanit:: test 512/512 (madde test listesi, 2 atlandı; yeni test_devir.test_biten_yarim_hat_adimlari: zincire yazılan yarım hat adımları Biten satırında sayılır, bayat / onay bekleyen / önceki oturumdaki sayılmaz, bitti olayıyla birlikte +N gösterilir); ruff check + format temiz; mypy temiz; dosya: motor/yolharitasi/devir.py, dosya: tests/test_devir.py
- [x] **21** Devir kartı 'Sırada' satırı kişide bekleyen onay turu varken açık dal maddesini öneriyor [id:: mot-bey-21] ^mot-bey-21
  - kabul:: kişiden onay bekleyen hat konusu varken Sırada onu ya da Senden satırını öne alır; testle
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/devir.py,tests/test_devir.py
  - sade:: Kişi bir onay beklerken kart başka işi 'sırada' diye göstermesin.
  - bulundu:: yay-her-12
  - karar:: K-0580
  - oncelik:: P3
  - kanit:: test 19/19 (tests.test_devir; yeni test_onay_turu_bekleyen_sirada_onde); ruff check temiz; mypy temiz; dosya: motor/yolharitasi/devir.py, dosya: tests/test_devir.py
- [x] **22** Karar sorgusu ilk uzun kararla sınırı dolduruyor, asıl cevap kesiliyor [id:: mot-bey-22] ^mot-bey-22
  - kabul:: ne_karar_verildi her karar satırında soruyu kısaltır, cevabı her zaman gösterir; ikinci projede 'devloop' sorusunda K-0026 ve cevabı çıkar; testle
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/beyin.py,tests/test_beyin.py
  - sade:: Karar sorusunda uzun ilk karar bütün yeri kaplıyor; asıl karar ve cevabı görünmüyor.
  - bulundu:: yay-her-13
  - kanit:: test 118/118 (10 dosya), ruff temiz, mypy temiz; dosya: motor/yolharitasi/beyin.py, tests/test_beyin.py: test_ne_karar_verildi_uzun_karar_cevabi_kesmez
