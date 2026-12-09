---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (28. parça)

- [x] **135** Ekip dalı sınanırken sürücü canlı aşama yazar; panel takılma sanmaz [id:: mot-kos-135] ^mot-kos-135
  - kabul:: ekip_bekle → oto_al her dalı sınamadan/birleştirmeden önce kos_canli.json'a aşama yazar (ör. 'ekip dalı sınanıyor: <dal>', başlangıç zamanıyla), bitince kaldırır; paneldeki takılma uyarısı aşama varken çıkmaz, aşama metni kartta görünür; test: sahte calistir uzun sürerken canlı dosyada aşama var, sonra yok
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/kos.py, motor/yolharitasi/ekip_kos.py, tests/test_ekip_kos.py
  - kaynak:: 2026-12-08 23:30: panel '⚠ Takılmış olabilir: 26 dk sessiz · süreç yaşıyor'; sürücü (pid 21128) oto_al içinde yh/laptop/mot-kos-132 tam takımını sınıyordu (23:21:58'den beri), kos_canli.json son 23:02:49
  - sade:: Laptop işini sınarken panel yanlışlıkla 'takılmış olabilir' demesin
  - karar:: K-0577
  - kanit:: test 71/71 tests/test_ekip_al.py tests/test_ekip_kos.py tests/test_kos_ekip_bekle.py tests/test_bosta_kuyruk.py tests/test_ekip_esit.py · dosya: motor/yolharitasi/ekip_kos.py · dosya: tests/test_ekip_kos.py · ruff/mypy temiz · panel aşama varken takılma uyarısını zaten bastırıyor (extension.js:978, kokpit.js:372)
- [x] **136** Kapısı kapalı son evre maddesi [/] kalınca iki makinenin koşusu bekliyor [id:: mot-kos-136] ^mot-kos-136
  - kabul:: son evre [/] maddesi seçimde geri bırakılır, sahiplik kalkar, sıra sürer; testle
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_evre_ac_kapat.py
  - kaynak:: YAY-HER-12b kilidi 2026-12-09
  - sade:: Son aşamadaki yarım iş öbür işleri bekletmesin, geri bırakılsın.
  - kanit:: commit d82b0277 · test 3807/3807 (skipped=18) · ruff, mypy temiz
