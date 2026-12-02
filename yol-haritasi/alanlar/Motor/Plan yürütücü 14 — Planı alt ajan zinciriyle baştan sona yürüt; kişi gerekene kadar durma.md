---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (14. parça)

- [x] **78b** Paralel sınaması: iki iş ağacında hazırlık ve test aynı anda; sonuç kaydı, oto kip geçmeyen projede tek ajan [id:: mot-kos-78b] [dependsOn:: mot-kos-78a] ^mot-kos-78b
  - ust:: mot-kos-78
  - kabul:: yh kos sina: iki ağaçta test aynı anda; ikisi geçer ve ağaçlar temiz kalırsa geçti; sonuç _durum/paralel_sinama.json; gecti() okur
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/paralel_sinama.py, motor/yolharitasi/cli.py
  - kaynak:: [[F-0053 Otomatik ajan sayısı çakışmasız iş varsa 2-3 ajan, yoksa 1]]
  - sade:: Projede ajanların aynı anda test çalıştırabildiği bir kez denenir; olmazsa tek ajan kalır.
  - kanit:: test 2070/2070 (tam takım); ruff temiz; mypy temiz; kod commit 0013e6c; tests.test_paralel_guvence_78: sınama geçer ve ağaçlar kalkar, komut değişince eski, test yok / kırık / kirli geçmez, paylaşılan kilit dosyası aynı anda yakalanır; dosya: motor/yolharitasi/paralel_sinama.py, motor/yolharitasi/cli.py
- [x] **78c** Çakışma sınırı: paralel kipte dalın gerçek farkı denetlenir; başka yuvanın dosyası ise birleştirilmez ve seri döner, değilse genişleme kaydı [id:: mot-kos-78c] ^mot-kos-78c
  - ust:: mot-kos-78
  - kabul:: dal farkı (merge-base..dal) madde listesi, yeni test ve kendi testi dışında: başka çalışan yuvanın listesindeyse ihlal (birleşmez, seri), değilse olay yazma_genisledi
  - efor:: opus-high
  - dosyalar:: motor/yolharitasi/paralel_sinir.py, motor/yolharitasi/esdongu.py
  - kaynak:: [[F-0053 Otomatik ajan sayısı çakışmasız iş varsa 2-3 ajan, yoksa 1]]
  - sade:: Bir ajan başka ajanın dosyasına yazarsa işi birleştirilmez, tek başına yeniden yürür.
  - kanit:: test 2070/2070 (tam takım); ruff temiz; mypy temiz; kod commit 0013e6c; tests.test_paralel_guvence_78: denetle serbest / ihlal / genişleme, dal farkı gerçek git; uçtan uca başkasının dosyası birleşmez ve seri yeniden koşar, sahipsiz dosya genişler ve birleşir; dosya: motor/yolharitasi/paralel_sinir.py, motor/yolharitasi/esdongu.py
- [x] **79** Oto kipte çakışma kuralı: paralel_acik oto değerini tanımıyor, dosya kuralı yerine eski alan kuralı uygulanıyor [id:: mot-kos-79] ^mot-kos-79
  - kabul:: paralel_acik = etkin yuva sayısı > 1 (oto ve sınama geçti: dosya kuralı; sınama yok: tek ajan); tamsayı davranışı aynı
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sahiplik.py
  - sade:: Otomatik kipte de ajanlar yalnız dosyaları ayrıysa birlikte çalışır.
  - bulundu:: mot-kos-75a
  - kanit:: test 44/44 ilgili takımlar (test_oto_cakisma_79, test_oto_yuva_75a, test_sahiplik, test_esdongu_71c, test_paralel_guvence_78, test_paralel_plan_69a, test_yuva_71b); test_oto_cakisma_79 eski kodda düşer; tam takımda tek kırmızı test_esdongu_71c yük altında kararsız, değişiklik öncesi e45928e'de de düşüyor (ayrı madde MOT-KOS-80); ruff temiz; mypy temiz; dosya: motor/yolharitasi/sahiplik.py, tests/test_oto_cakisma_79.py
  - bulunan:: 0/1
- [ ] **80** Eşzamanlı döngü testi yük altında kararsız: aynı dosyalı üçüncü iş iki denemede kapanmıyor, engele düşüyor [id:: mot-kos-80] ^mot-kos-80
  - kabul:: 4 kopya aynı anda 5 tur (20 koşu) 0 kırmızı; neden yazılı (test zamanlaması mı, sürücü yarışı mı); değişiklik öncesi commit e45928e'de de 12'de 2 düşüyordu
  - efor:: opus-high
  - dosyalar:: tests/test_esdongu_71c.py, motor/yolharitasi/esdongu.py
  - sade:: Bir test makine yoğunken ara sıra yanlış alarm veriyor; nedeni bulunup kalıcı düzeltilir.
  - bulundu:: mot-kos-79
  - oncelik:: P3
- [ ] **81** Paralel koşuda iş kapanışı arada kayboluyor (sahte işçiyle 5-6 iş, 2-3 yuva) [id:: mot-kos-81] ^mot-kos-81
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/esdongu.py,motor/yolharitasi/islem.py
  - sade:: Aynı anda çalışan ajanlardan biri işini bitirse de madde bazen açık kalıyor.
  - bulundu:: mot-kos-75b
  - oncelik:: P3
- [ ] **82** Kilit bırakılırken Windows yarışı: bekleyen okuyucu açıkken unlink PermissionError [id:: mot-kos-82] ^mot-kos-82
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/olay.py,tests/test_olay_kilit.py
  - sade:: Üç ajan aynı anda iş bitirince harita kilidi silinemiyor; yarışa dayanıklı olmalı.
  - bulundu:: mot-kos-77c
  - oncelik:: P3
