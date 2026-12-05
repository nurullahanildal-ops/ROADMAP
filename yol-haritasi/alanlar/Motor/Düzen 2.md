---
tur: alan
kategori: "[[Motor]]"
kod: MOT-DZN
---
# Düzen — her madde yerli yerinde (2. parça)

- [x] **2b-1** İkinci proje bağı biçimi ve geldigi alanı [id:: mot-dzn-2b-1] ^mot-dzn-2b-1
  - ust:: mot-dzn-2b
  - kabul:: bicim.py ikinci:<proje>:<kod> bağını ve geldigi:: alanını tanır; test_tasi_proje'de ayrıştırma testi geçer
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/bicim.py,tests/test_tasi_proje.py
  - sade:: Harita, başka projedeki maddeye verilen bağı ve maddenin nereden geldiğini okuyabilir.
  - oncelik:: P2
  - kanit:: ikinci_bag_coz ve IKINCI_RE bicim.py'ye eklendi; geldigi BILINEN_ALANLAR'da; test_tasi_proje 11/11 OK, mypy+ruff temiz
- [x] **2b-2** Taşımada bağ kırma/koruma ve varsayılan ikinci bağ [id:: mot-dzn-2b-2] [dependsOn:: mot-dzn-2b-1] ^mot-dzn-2b-2
  - ust:: mot-dzn-2b
  - kabul:: yh/is/MOT-DZN-2B dalındaki ceb82522 işi (bagli birlikte|kir, geldigi::, iki günlüğe olay) main'e alınır; sınırı aşan bağ varsayılan olarak ikinci:<proje>:<kod> olur; test_tasi_proje geçer, ruff+mypy temiz
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/tasi.py, tests/test_tasi_proje.py, motor/yolharitasi/dogrula.py
  - sade:: Başka projeye taşınan maddenin bağları kopmaz, karşı projeyi gösteren bağa dönüşür.
  - oncelik:: P2
  - kanit:: tasi(bagli='kir'): ikinci: dönüşümü, geldigi:: ekleme, iki günlüğe olay, kaynak bağ güncelleme; 28 test OK, ruff+mypy temiz
- [x] **2b-3** Doğrulamada ikinci proje bağı uyarısı [id:: mot-dzn-2b-3] [dependsOn:: mot-dzn-2b-2] ^mot-dzn-2b-3
  - ust:: mot-dzn-2b
  - kabul:: dogrula ikinci: bağını hata saymaz, hedef proje/kod çözülmezse uyarı verir; test_tasi_proje'de uyarı testi geçer
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/dogrula.py,tests/test_tasi_proje.py
  - sade:: Harita denetimi başka projeye giden bağı tanır, kopuksa uyarır.
  - oncelik:: P2
  - kanit:: test_ikinci_bag_cozulemeyen_uyari geçti (30/30); lint + mypy temiz
- [x] **2b-4** Taşı komutuna --bagli seçeneği [id:: mot-dzn-2b-4] [dependsOn:: mot-dzn-2b-3] ^mot-dzn-2b-4
  - ust:: mot-dzn-2b
  - kabul:: yh tasi --bagli birlikte|kir komut satırından çalışır, varsayılan ikinci: bağıdır; test_tasi_proje'de komut testi geçer, ruff+mypy temiz
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_tasi_proje.py
  - sade:: Kişi taşırken bağların birlikte mi gideceğini yoksa kopacağını komutta seçebilir.
  - oncelik:: P2
  - kanit:: cli.py'ye --bagli choices=(birlikte|kir) default=kir eklendi, a.bagli tasi.tasi'ye iletildi; test_bagli_komut_satirindan_calisir eklendi; 17/17 test OK, ruff+mypy temiz
