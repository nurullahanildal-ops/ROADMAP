---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (9. parça)

- [x] **28d** Kart yerleşimi: gövde kendi içinde kayar, Senden beklenen geniş, hatalar alt şeride, kararlar tekrarsız; 1600 ve 1280 ekran denetimi [id:: mot-hrt-28d] ^mot-hrt-28d
  - ust:: mot-hrt-28
  - efor:: sonnet-medium
  - sade:: Kartlar taşmaz, sorular geniş yerde, metro ilk ekranda
  - kanit:: test 900/900 · ruff temiz · mypy temiz · test_harita_ekran 1600x1000 ve 1280x800: yatay kaydırma 0, taşan kart 0, metro ilk ekranda · ekran: yol-haritasi/_durum/ekran/
- [x] **28e** Kenar kokpitte çalışan ajan: işi, süresi, adım sayısı, son 5 adım; koşu durunca son çıkış; ajan adımında yenilenir (test) [id:: mot-hrt-28e] ^mot-hrt-28e
  - ust:: mot-hrt-28
  - efor:: sonnet-medium
  - sade:: Soldaki kokpit panelinde de çalışan ajanın adımları canlı görünür
  - kanit:: test 901/901 · ruff temiz · mypy temiz · tests/test_harita_kenar.py test_kenar_canli_ajan + test_kenar_gorunumu
