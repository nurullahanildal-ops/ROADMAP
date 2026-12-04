---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (22. parça)

- [ ] **120** Makine ayarında yuva = 0: makine yalnız test / yh uzak için açık, ajan yuvası almaz [id:: mot-kos-120] ^mot-kos-120
  - kabul:: 1) makineler.toml yuva 0–16; 0'da sürücü (uzak_yuva.dagit) yuva açmaz. 2) Kokpit 'Laptopta başlat' (yh kos uzak) yuva 0 makinede reddeder, iş ayırmaz. 3) yh uzak (test) etkilenmez. 4) TDD + TASARIM §30 + ders.
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/makine.py, motor/yolharitasi/ikinci.py, tests/test_makine_1a.py, tests/test_uzak_baslat.py, docs/TASARIM.md
  - kaynak:: kişi kararı 2026-12-04: laptop şimdilik yalnız test; uzak ajan yuvası istem takılması (MOT-KOS-117) düzelene kadar kapalı
  - sade:: İkinci bilgisayar yalnız test için açık kalabilsin, ona ajan işi gitmesin.
