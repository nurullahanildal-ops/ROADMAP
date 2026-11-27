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
  - kanit:: test: tests.test_islem.test_gecersiz_alan_degeri_reddedilir_nota_yazilmaz (oncelik yuksek / boyut XL / efor opus / kisi ben reddedilir, not değişmez, ileti doğru biçimi söyler); islem.alanlari_denetle ekle'de kilitten önce; yh oncelik argparse choices + yeniden.oncelik P0–P3; tam takım 264 test, ruff ve mypy temiz
  - sorun:: S-0020
- [ ] **3** Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur [id:: mot-cek-3] ^mot-cek-3
  - kabul:: yh dogrula 0 uyarı; kimlik sayısı aynı
  - boyut:: S
- [ ] **4** test_devir.test_kendi_haritasi düşüyor: gerçek harita 'Biten' satırı 'kanıt (test|commit|ölçüm|kişi)' yerine 'kanıt eklenti/…' (dosya kanıtı) gösteriyor [id:: mot-cek-4] ^mot-cek-4
  - boyut:: S
  - bulundu:: mot-cek-2
- [ ] **5** Kanıtta başka depo commit'i: repo@sha biçimi (ör. RoadMapSkill@8b1326c, ikinci-proje@5f05105); şimdi her SHA yalnız bu depoda aranıyor [id:: mot-cek-5] ^mot-cek-5
  - bulundu:: yay-her-3
- [ ] **6** Okuma komutları başka projede durum yazmasın: saglik / sor kaldigimiz_yer imleç (basla) ve harita üretimi yapıyor; keşif ve okuma kipinde salt okuma [id:: mot-cek-6] ^mot-cek-6
  - bulundu:: yay-her-3
