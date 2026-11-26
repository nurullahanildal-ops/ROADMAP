---
tur: alan
kategori: "[[Motor]]"
kod: MOT-CEK
---
# Çekirdek

Amaç: motorun çekirdeği (TASARIM §16 Y1).

- [x] **1** Y1 Motor çekirdeği: ayrıştırıcı, ağ + döngü, sıralama, imleç, basla / bitti / iptal / ekle, sorun akışı, init + yazilim şablonu, kapılar, biçim sürümü, olay günlüğü, dogrula, SIMDI.md [id:: mot-cek-1] ^mot-cek-1
  - kabul:: §16 Y1 kabul sütunu: testler (örnek kasa, Türkçe adlar), ruff + mypy temiz, LF, kendi haritasında dogrula temiz
  - dogrulama:: py -3.12 -m unittest discover -s tests -t .
  - kanit:: test 40/40; ruff + mypy temiz; LF; kendi haritasında dogrula temiz
