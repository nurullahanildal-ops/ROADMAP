---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (29. parça)

- [x] **140** Elle yh bitti commit'i de sınama kuyruğuna girsin [id:: mot-kos-140] ^mot-kos-140
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/koruma.py, tests/test_sinama_kuyruk.py
  - sade:: elle kapanışta atılan commit de test kuyruğuna girer
  - bulundu:: mot-kos-137d
  - oncelik:: P3
  - kanit:: test 13/13 tests.test_sinama_kuyruk; dosya: motor/yolharitasi/koruma.py, tests/test_sinama_kuyruk.py
- [x] **141** Sürücü SHA testinde kodlama belirtimi eksik [id:: mot-kos-141] ^mot-kos-141
  - efor:: sonnet-medium
  - dosyalar:: tests/test_kos_surucu.py
  - sade:: bir eski test denetime takılıyor; yazı kodlaması belirtilince düzelir
  - bulundu:: eko-ckr-7c
  - oncelik:: P3
  - kanit:: test 4/4 tests.test_altsurec_kodlama tests.test_kos_surucu · dosya: tests/test_kos_surucu.py · ruff/mypy temiz
- [x] **142** Vekil makine / sahiplik sorularını kritik say, cevaplamasın [id:: mot-kos-142] ^mot-kos-142
  - efor:: sonnet-medium
  - kaynak:: K-0765
  - dosyalar:: motor/yolharitasi/suzgec.py,motor/yolharitasi/vekil.py
  - kabul:: Makine / sahiplik / hangi bilgisayar sorusu (makine_alan, makine::, sahiplik) süzgeçte kritik sayılır; vekil cevaplamaz, kişiye kalır; regresyon testi K-0751 sorusuyla
  - sade:: Hangi bilgisayarın hangi işi yapacağı sorusunu vekil değil kişi cevaplar
  - oncelik:: P3
  - kanit:: test 2367/2367 (13 atlandı; tests/test_vekil.py yeni 2 test, K-0751 sorusuyla) · dosya: motor/yolharitasi/suzgec.py · ruff/mypy temiz
- [x] **143** Panel cevabı 'elle oturuma izin veriyorum' olan madde işçiye değil ana oturuma gitsin [id:: mot-kos-143] ^mot-kos-143
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_kos.py
  - sade:: Elle oturuma izin verilen iş ağsız işçiye gidiyor ve yapılamadan dönüyor.
  - kuyruk:: sonra
  - bulundu:: eko-dsk-16
  - oncelik:: P3
  - kanit:: test 79/79 tests/test_kos.py, test_ana_oturum_127, test_sira, test_elle_oturum, test_kos_surekli_128 · ruff/mypy temiz · düzeltme zaten a8532723 (EKO-DSK-25), burada panel cevabı testi eklendi · dosya: tests/test_kos.py · 260 dosyalık liste süre sınırında durdu, sonuç alınmadı
- [x] **145** Karar cevabı açık dış sorunu olan maddeyi koşuya geri açıyor [id:: mot-kos-145] ^mot-kos-145
  - kabul:: cevap açık dis/engel sorunu varken kutuyu boşaltmaz; 'kuyruktan çıkarılsın … birlikte yapılsın' ve 'koşu durdurulup' elle_oturum_mu True
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/suzgec.py,motor/yolharitasi/sira.py
  - sade:: Kişi 'koşu durunca birlikte yapalım' deyince iş yine koşuya giriyor, boşa token yakıyor
  - kuyruk:: sonra
  - bulundu:: eko-dsk-3d
  - kanit:: test 3240/3240 (13 atlandı) bağlı liste + tests/test_cevap_engel_145.py · son satır kırımından sonra test 72/72 · ruff/mypy temiz · dosya: motor/yolharitasi/suzgec.py
