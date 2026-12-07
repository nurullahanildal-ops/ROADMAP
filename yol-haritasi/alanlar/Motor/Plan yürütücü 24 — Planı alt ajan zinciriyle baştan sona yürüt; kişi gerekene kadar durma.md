---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (24. parça)

- [x] **128** Tek komutlu sürekli koşu: kişi durdurana kadar durmaz, eski yh kurulumu kendiliğinden tazelenir [id:: mot-kos-128] ^mot-kos-128
  - efor:: sonnet-medium
  - oncelik:: P0
  - kaynak:: kişi isteği 2026-12-07
  - sade:: Koşu tek komutla başlar, sen durdurana kadar sürer, kurulum kendiliğinden güncellenir
  - [x] **128a** Sürekli koşu: soru, sorgu, hazır iş yokluğunda çıkmaz, 5 dk bekleyip yeniden seçer; yalnız dur --kisi ve sert hata durdurur [id:: mot-kos-128a] ^mot-kos-128a
    - kabul:: gece kipinde DUR kişi / hazır madde yok / sorgu / başka oturum için sürücü çıkmaz (sıralı ve paralel döngü); git ihlali, duraklatma, bulunamayan madde durdurur; dur --kisi bekleyişi keser; test
    - efor:: sonnet-medium
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,motor/yolharitasi/esdongu.py,tests/test_kos_surekli_128.py
    - sade:: Koşu iş bekleyince kapanmaz, bekler ve sürer
    - soru:: Yeni maddelerde yer / sıra: MOT-KOS-128a sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/kos.py), aralarında bağ yok (+2 madde daha). Ne yapılsın?
    - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - secenek:: Maddeler böyle kalsın
    - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - karar:: K-0435
    - kanit:: dosya: motor/yolharitasi/kos.py bosta_bekler_mi / bosta_bekle / SERT_DUR, _sur surekli; motor/yolharitasi/esdongu.py surekli; kos durum 'bekliyor (…)'; tests/test_kos_surekli_128.py 10 test (soru + boş sıra + plan bitti bekler, kişi dur keser, sert hata bekletmez, surekli kapalı eski sözleşme, paralel döngü de bekler); tam takım 3538 test OK (12 atlandı), ruff + mypy temiz
  - [x] **128b** Her seçimden sonra eski yh kurulumu (kur_kullanici --guncelle) iki hesapta kendiliğinden tazelenir; iki makinede de [id:: mot-kos-128b] ^mot-kos-128b
    - kabul:: sürücü her PAKET seçiminden ve bekleyişten sonra kurulum_uyarilari eski/eksik hesap verirse o hesapta kur_kullanici --guncelle koşar, olay kurulum_tazele; yalnız CLI sürücüsü (testler gerçek eve dokunmaz); [kos] kurulum_tazele = false kapatır; test
    - efor:: sonnet-medium
    - oncelik:: P0
    - dosyalar:: motor/yolharitasi/kos.py,motor/yolharitasi/esdongu.py,motor/yolharitasi/cli.py,tests/test_kos_surekli_128.py
    - sade:: Her iş bitince iki bilgisayarda da yh kurulumu kendiliğinden güncellenir
    - soru:: Yeni maddelerde yer / sıra: MOT-KOS-128b sırasız olabilir: EKO-KTL-3c ile aynı dosya (motor/yolharitasi/cli.py), aralarında bağ yok (+13 madde daha). Ne yapılsın?
    - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - secenek:: Maddeler böyle kalsın
    - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - karar:: K-0437
    - kanit:: dosya: motor/yolharitasi/kos.py kurulum_tazele + tazele_cagir (her PAKET seçimi ve bekleyiş sonrası, hata koşuyu düşürmez), esdongu.py, cli.py kos sur tazele=kos.kurulum_tazele; [kos] kurulum_tazele=false kapatır; kurulmamış hesaba kurmaz; tests/test_kos_surekli_128.py KurulumTazeleTest 2 test; tam takım 3538 test OK (12 atlandı), ruff + mypy temiz. Gerçek iki makine denemesi: commit sonrası koşu başlayınca kurulum_tazele olayı ile görülecek
  - [x] **128c** /yh-kos tek komut: boş = sürekli koşu, dur = kişi durdurur; gündüz kipi komuttan kalkar [id:: mot-kos-128c] ^mot-kos-128c
    - kabul:: commands/yh-kos.md: boş -> yh kos devret --kip gece, dur -> yh kos dur --kisi, durum, hiz; devret azami öntanımı yüksek; reference/kos.md uyumlu
    - efor:: sonnet-low
    - oncelik:: P0
    - dosyalar:: commands/yh-kos.md,commands/yh-gece.md,skills/yh/reference/kos.md,motor/yolharitasi/cli.py
    - sade:: Koşu tek komutla başlar, yalnız sen durdurunca durur
    - soru:: Yeni maddelerde yer / sıra: MOT-KOS-128c sırasız olabilir: EKO-KTL-3c ile aynı dosya (motor/yolharitasi/cli.py), aralarında bağ yok (+11 madde daha). Ne yapılsın?
    - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - secenek:: Maddeler böyle kalsın
    - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
    - karar:: K-0439
    - kanit:: dosya: commands/yh-kos.md (boş = sürekli, dur = yh kos dur --kisi), commands/yh-gece.md takma ad, komutlar.py tek 'Koşu' tarifi, harita/kokpit.js tek 'Koşu' etiketi, cli --azami 10000, skills/yh/reference/kos.md sürekli koşu bölümü; test_komutlar_sekmesi, test_yapilanlar, test_eklenti, test_komut_yuku güncellendi; tam takım 3538 test OK (12 atlandı), ruff + mypy temiz
