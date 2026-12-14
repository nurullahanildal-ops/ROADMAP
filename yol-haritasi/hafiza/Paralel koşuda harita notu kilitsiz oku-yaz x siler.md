# Paralel koşuda harita notu kilitsiz oku-yaz [x] siler

- Tarih: 2026-12-13

## Belirti
test_limit_dur_71d ara sıra düşer: iki yuva bitirince bir maddenin [x]'i kaybolur; tek başına koşuda görünmez

## Sebep
Sürücünün bazı yolları (kos._sonraki geri bırakma, _ssh_elle_isaretle, _sinir_genislet, suzgec soru alanları) islem._kutu/_alan ile notu kilitsiz okuyup yazıyordu; okuma ile yazma arasında öbür yuvanın kilitli yh bitti yazısı gelince eski not geri yazılıyordu

## Çözüm
Oku-değiştir-yaz olay.harita_kilidi içinde ve notu kilit alındıktan SONRA okuyarak; harita_kilidi aynı iş parçacığında iç içe alınabilir, islem yardımcıları kilidi kendileri alır

## Nasıl yakalanır
Testlerde YH_KILIT_DENETIMI=1: kilitsiz alan notu yazısı YhHata verir; tests/test_kayip_guncelleme.py oku-yaz arasına A'nın bitti'sini sokar (30 tekrar)
