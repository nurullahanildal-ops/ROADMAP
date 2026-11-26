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
- [ ] **2** Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler [id:: mot-cek-2] ^mot-cek-2
  - kabul:: ekle ve oncelik geçersiz öncelik / boyut / efor / kisi değerinde hata verir, nota yazmaz; testli
  - boyut:: S
  - oncelik:: P2
  - dosyalar:: motor/yolharitasi/cli.py,motor/yolharitasi/islem.py
- [ ] **3** Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur [id:: mot-cek-3] ^mot-cek-3
  - kabul:: yh dogrula 0 uyarı; kimlik sayısı aynı
  - boyut:: S
