# Arka plan sürecinde DETACHED_PROCESS pencere yağmuru yapar

- Tarih: 2026-11-27

## Belirti
[soylendi] Windows'ta ardı ardına boş claude / cmd pencereleri açılır

## Sebep
[soylendi] DETACHED_PROCESS süreçte konsol yok; her konsol çocuğu (claude, git) yeni pencere açar. CREATE_NO_WINDOW ile birlikte verilirse yok sayılır. Testler de kancadan gerçek claude başlatıyordu

## Çözüm
[soylendi] Yalnız CREATE_NO_WINDOW (sürücüde CREATE_NEW_PROCESS_GROUP ile); KasaTesti limit tazelemeyi yamalar

## Nasıl yakalanır
[soylendi] tests/test_pencere.py: konsolsuz başlayan süreçte GetConsoleCP 0 döner
