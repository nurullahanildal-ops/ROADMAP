---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (7. parça)

- [x] **24** Kendi kabul ölçütü olan üst madde, çocukları bitince kanıtsız kendiliğinden kapanmasın [id:: mot-vrm-24] ^mot-vrm-24
  - kabul:: islem._ustleri_kapat: üst maddede kabul:: varsa ve kanit:: yoksa kutu x yazılmaz, 'kanıt bekliyor' kalır; test: çocukları iptal/bitti olan kabullü üst açık kalır, kabulsüz üst eskisi gibi kapanır
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/islem.py
  - sade:: Alt işler bitince ana iş, kendi şartı kanıtlanmadan bitti sayılmasın
  - soru:: Yeni maddelerde yer / sıra: MOT-VRM-24 sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/islem.py), aralarında bağ yok. Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0405
  - kanit:: test 1432/1432 geçti (8 atlandı), ruff ve mypy temiz; yeni testler test_islem.py: kabullü üst açık kalır, bitti ile kapanır
  - bulunan:: 1/1
- [x] **25** Tam takım süresi ve kırık oranı: yavaş ve yinelenen testleri ayıkla [id:: mot-vrm-25] ^mot-vrm-25
  - kabul:: Ölçüm: en yavaş 30 test ve yinelenen kapsam listesi; tam takım süresi 2026-12-07 ölçümünden (521 sn, 3492 test) en az %30 kısalır; son 10 tam takım koşusunun kırık oranı raporlanır; davranış kapsamı düşmez (silinen test için gerekçe)
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P1
  - sade:: Testler daha kısa sürsün, koşu her maddeden sonra dakikalarca beklemesin
  - soru:: MOT-VRM-25 için test sürelerini ölçmek tam takımı bir kez koşmayı gerektiriyor; otomatik izin bunu reddetti. Ölçüm koşusuna izin veriyor musun?
  - secenek:: Geçici kopyada bir kez ölçüm koşusuna izin ver
  - secenek:: Ölçmeden yalnız paralel sayısını 4'ten 8'e çıkarıp sürücü koşusuyla sına
  - secenek:: Maddeyi ertele
  - oneri:: Geçici kopyada bir kez ölçüm koşusuna izin ver
  - karar:: K-0429
  - kanit:: Geçici kopyada ölçüm (K-0429): gece kipi 8 süreç 3520 test 272 sn (taban 521 sn, %48 kısa); gündüz 4 süreç 311, 8 süreç 205 sn; test hatası yok (5 modülde 0 test, çıkış 5). Varsayılan süreç sayısı çekirdeğe göre 4-8. En yavaş 30, yinelenen 5 çift (silinen yok), son 10 koşu 5 kırık (%50): docs/OLCUM-TEST-SURESI.md. 4 ilgili test modülü 35 test OK, ruff ve mypy temiz.
- [x] **26** Kanıt bekleyen üst madde haritada ve sırada bitmiş görünmesin [id:: mot-vrm-26] ^mot-vrm-26
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/harita.py,tests/test_islem.py
  - sade:: Kendi ölçütü olan üst iş kanıt verilene kadar ekranda ve sırada bitmiş sayılmasın
  - kuyruk:: sonra
  - bulundu:: mot-vrm-24
  - soru:: Yeni maddelerde yer / sıra: MOT-VRM-26 sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/harita.py), aralarında bağ yok. Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0415
  - kanit:: test 477/477 (etkilenen 482, 5 atlandı); ruff temiz, mypy 167 dosya temiz; test_kabullu_ust_kanitsiz_kapanmaz açık kalmayı doğrular; kanit_bekliyor günlük kaydı artık düşmüyor, testteki beklentisi kaldırıldı: MOT-VRM-27
  - bulunan:: 1/1
- [x] **27** Kanıt bekleyen üst için günlük kaydı geri gelsin, ölü dal temizlensin [id:: mot-vrm-27] ^mot-vrm-27
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/islem.py,tests/test_islem.py
  - sade:: Ana iş kanıt beklemeye geçince günlüğe yine not düşülsün
  - bulundu:: mot-vrm-26
  - soru:: Yeni maddelerde yer / sıra: MOT-VRM-27 sırasız olabilir: EKO-CKR-6b ile aynı dosya (motor/yolharitasi/islem.py), aralarında bağ yok (+1 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - karar:: K-0421
  - oncelik:: P3
  - kanit:: test 1432/1432 (8 atlandı) .yolharitasi/testler/mot-vrm-27.txt listesi · dosya: motor/yolharitasi/islem.py · dosya: tests/test_islem.py · ruff/mypy temiz
