# Commit önerisi yeni biten işin dosyasını eski maddeye veriyordu

- Tarih: 2026-12-04

## Belirti
[soylendi] Koşu sonu commit'i: 105c'nin TASARIM/README değişikliği 113b/136b/KOS-4 iletisine gitti; dosyalar:: alanı olmayan 124/125/129'un kaynak kodu sahipsiz kaldı, testleri başka commit'e girdi, HEAD kırık (mimari.py commit'siz kesif.import_satiri'ye bağlı).

## Sebep
[soylendi] gonder._sahip eşitlikte harita sırasındaki ilk (en eski) maddeyi seçiyordu; yalnız dosyalar:: okunuyordu, kanit:: içindeki 'dosya: yol' okunmuyordu.

## Çözüm
[soylendi] _sahip sırası: öncelik > son bitti olayı zamanı > desen özgüllüğü > harita sırası; dosyalar:: yoksa kapanmış maddenin kanıtındaki yollar aday (_kanit_yollari). tests/test_gonder_bitis.py.

## Nasıl yakalanır
[soylendi] yh commit önerisinde grup adı son biten maddeyle uyuşmuyorsa ya da SAHİPSİZ'de motor/ kaynak dosyası varsa; git show HEAD:<dosya> ile commit'li kodun çağırdığı ad var mı bak.
