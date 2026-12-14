# Kapı fonksiyonuna harita taraması eklemek sıralamayı kareye çıkarır

- Tarih: 2026-11-28

## Belirti
[soylendi] test_2000_madde ölçek testi 2.0 sn sınırını aştı (2.07 sn), başka test kırılmadı

## Sebep
[soylendi] sira.kod_kapisi her madde için çağrılır; içine bütün haritayı gezen bekleyen_tur araması eklenince sıralama O(n²) oldu

## Çözüm
[soylendi] sonuç yüklenmiş Harita nesnesi başına bir kez hesaplanıp nesnede saklanır (harita yazımdan sonra zaten yeniden yüklenir)

## Nasıl yakalanır
[soylendi] kapi / kod_kapisi / bekleme_nedeni içine döngü eklerken test_haritaveri_ayrinti ölçek testini ayrıca koş
