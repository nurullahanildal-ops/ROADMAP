# Alt süreçle geçici klasöre yazan test kendi TEMP'ini vermeli

- Tarih: 2026-12-08

## Belirti
[soylendi] Tam takım TEMP'te yh-uzak artığı bıraktı

## Sebep
[soylendi] Node alt süreci os.tmpdir() altına sabit adlı klasör yazdı; test yalnız dosyayı sildi

## Çözüm
[soylendi] Alt sürece TEMP, TMP, TMPDIR olarak TemporaryDirectory verilir

## Nasıl yakalanır
[soylendi] Testi boş bir TEMP ile koş, sonra klasörün boş olduğuna bak
