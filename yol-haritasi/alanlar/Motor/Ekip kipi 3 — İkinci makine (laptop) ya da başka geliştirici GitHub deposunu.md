---
tur: alan
kategori: "[[Motor]]"
kod: MOT-EKP
---
# Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (3. parça)

- [x] **20** Harita notu birleştirme: geri bırakılan madde ile kapanış çakışıyor [id:: mot-ekp-20] ^mot-ekp-20
  - kabul:: ata açıkken bir yan kapattı, öbür yan yalnız açık hâller arasında oynadıysa kapanış alınır; yeniden açma ve iki kapanış çakışır; testle
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/birlesim_surucu.py,tests/test_ekip_durum.py
  - kaynak:: YAY-HER-12b ekip al çakışması 2026-12-09
  - sade:: Biri işi bırakırken öbürü kapatınca notlar çakışmasın, kapanış kalsın.
  - kanit:: commit 10ca5aed; test 20/20 (tests.test_altsurec_kodlama tests.test_ekip_durum); dosya: motor/yolharitasi/birlesim_surucu.py
- [x] **25** test_bekci ana dalda kırık: K-0659 cevabındaki öteki proje adı bekçiye takılıyor [id:: mot-ekp-25] ^mot-ekp-25
  - efor:: sonnet-medium
  - dosyalar:: tests/test_bekci.py,motor/yolharitasi/gizlilik.py
  - sade:: Ad gizliliği testi bir karar notuna takılıyor; düzelmeden laptop işi birleşmez
  - bulundu:: mot-ekp-22
  - oncelik:: P3
  - kanit:: test: tests.test_bekci 4/4 geçti (test_obur_proje_adi_yok dahil); gizlilik testleri 42/42 geçti; kod değişikliği gerekmedi, ana dal birleşmesiyle düzelmiş
