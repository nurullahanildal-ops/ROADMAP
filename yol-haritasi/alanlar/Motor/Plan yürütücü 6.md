---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (6. parça)

- [x] **33** Yazma kancası proje dışına yazmayı da reddediyor (geçici klasör) [id:: mot-kos-33] ^mot-kos-33
  - kabul:: yazma kancası yalnız proje kökü altındaki yolları reddeder; kök dışı (%TEMP%, scratchpad) geçer; test: kök içi ret, kök dışı geçer
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Gece sürücüsü çalışırken bile projenin dışındaki geçici dosyalara yazılabilmeli
  - kaynak:: [[F-0014 Sürücü yazma kuyruğu sohbet beklemez, commit yalnı]]
  - kanit:: test: tests.test_kos 70/70 OK (yeni test_yazma_kancasi_kok_disi_gecer: kök içi + göreli ret, kök dışı geçer); ruff, mypy temiz; motor/yolharitasi/kanca.py _kok_disi
