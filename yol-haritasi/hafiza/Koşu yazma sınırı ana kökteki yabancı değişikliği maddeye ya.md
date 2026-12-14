# Koşu yazma sınırı ana kökteki yabancı değişikliği maddeye yazdı

- Tarih: 2026-12-05

## Belirti
[soylendi] İş ağacında yürüyen madde kapanırken kos_genislet 37 konu dışı dosyayı dosyalar alanına ekledi, commit'e de aldı

## Sebep
[soylendi] Sınır denetimi ve commit listesi ana kökün taban farkını kullanıyordu; o sırada başkasının commit'lenmemiş değişikliği maddeye atfedildi

## Çözüm
[soylendi] İş ağacındaki işte ana kök farkından yalnız işçi yazı kaydındaki dosya sayılır; 8 üstü ya da kayıtta olmayan dosya kendiliğinden genişletilmez (MOT-PRJ-14)

## Nasıl yakalanır
[soylendi] tests/test_sinir_yabanci_14.py; olaylar.jsonl kos_genislet dosya sayısı
