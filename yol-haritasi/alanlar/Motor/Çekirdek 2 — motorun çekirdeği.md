---
tur: alan
kategori: "[[Motor]]"
kod: MOT-CEK
---
# Çekirdek (2. parça)

- [x] **12** yh cevap: 'bekle' / 'hayır' cevabı maddeyi açmasın; [?] kalsın ya da engel sorunu açsın [id:: mot-cek-12] ^mot-cek-12
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py
  - sade:: Kişi 'bekle' dediğinde iş yanlışlıkla sıraya girmesin.
  - bulundu:: yay-her-1m
  - kanit:: test 794/794 OK (1 atlandı) stdin açık; test_suzgec 18/18 yeni regresyon testi; ruff + mypy temiz; commit yok (kişiye sorulacak)
  - bulunan:: 1/1
- [x] **13** İstek I-0001: hata MOT-CEK-12 için çözüm üret [id:: mot-cek-13] ^mot-cek-13
  - oncelik:: P0
  - kaynak:: istek I-0001
  - sade:: Panelden gelen hata isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-cek-12
  - kanit:: test 803/803 OK; ruff temiz; mypy temiz (66 dosya); MOT-CEK-12 ret nedeni 791/794 yeniden üretilmedi, tam takım geçiyor
