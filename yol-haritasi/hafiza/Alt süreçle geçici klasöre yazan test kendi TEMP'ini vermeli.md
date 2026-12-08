# Alt süreçle geçici klasöre yazan test kendi TEMP'ini vermeli

- Tarih: 2026-12-08

## Belirti
Tam takım TEMP'te yh-uzak artığı bıraktı

## Sebep
Node alt süreci os.tmpdir() altına sabit adlı klasör yazdı; test yalnız dosyayı sildi

## Çözüm
Alt sürece TEMP, TMP, TMPDIR olarak TemporaryDirectory verilir

## Nasıl yakalanır
Testi boş bir TEMP ile koş, sonra klasörün boş olduğuna bak
