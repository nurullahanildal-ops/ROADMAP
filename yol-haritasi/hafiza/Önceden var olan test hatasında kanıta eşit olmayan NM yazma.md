# Önceden var olan test hatasında kanıta eşit olmayan N/M yazma

- Tarih: 2026-12-01

## Belirti
[soylendi] yh bitti 'testler geçmemiş: 1670/1671' ile reddediyor, madde kapanmıyor

## Sebep
[soylendi] kanit.py her N/M oranında N=M ister; ilgisiz önceki hata da oranı bozar

## Çözüm
[soylendi] yh kos onceki-test ile önceki hatayı doğrula; kanıta yalnız maddenin geçen testini (ör. test 9/9) yaz, önceki hatayı oransız an, ayrı iş aç

## Nasıl yakalanır
[soylendi] kanıt metninde N/M ile N≠M var mı bak
