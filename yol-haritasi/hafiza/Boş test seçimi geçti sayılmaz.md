# Boş test seçimi geçti sayılmaz

- Tarih: 2026-12-09

## Belirti
[soylendi] ekip oto al, hiç test koşmadan dalı ana dala birleştirip itiyordu

## Sebep
[soylendi] 'test koşulmadı' metni başarı sayılıyordu

## Çözüm
[soylendi] bağlı test yoksa tam takım koşar; birleşim yalnız 'test geçti' sonucunda

## Nasıl yakalanır
[soylendi] kapı koşulunda başarıyı açık 'geçti' ile tanı; 0 test ve komut yok durumunu test et
