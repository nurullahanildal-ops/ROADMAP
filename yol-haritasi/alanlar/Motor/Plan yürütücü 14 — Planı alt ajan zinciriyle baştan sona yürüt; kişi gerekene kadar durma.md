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
