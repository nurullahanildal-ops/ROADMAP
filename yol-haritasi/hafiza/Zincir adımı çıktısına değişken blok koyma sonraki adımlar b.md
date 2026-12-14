# Zincir adımı çıktısına değişken blok koyma: sonraki adımlar bayatlar

- Tarih: 2026-12-01

## Belirti
[soylendi] yh yarim <eylem> çıktısına yeni bilgi (ör. önce / sonra kıyası, zaman) eklenince aynı sonuçla yeniden koşmada bile sonraki yarım hat adımları bayat oluyor

## Sebep
[soylendi] cli yarim komutunun bütün stdout'u zincir.kaydet'e gider; imza çıktının sha1'i, imza değişince kanonik sırada sonraki adımlar bayatlar

## Çözüm
[soylendi] değişken / ek bilgi zincire yazmayan yolda verilir (yh taban, bitiş kartı); paylaşılan metin işlevine bayrak (taban.metin kiyasla=False) ile yarim yolu eski çıktıda tutulur

## Nasıl yakalanır
[soylendi] test: yh yarim <eylem> iki kez aynı girdiyle koşulur, zincir.oku adimlar[kod][imza] değişmemeli (test_zincir_adimi_yeniden_alininca_bayatlamaz)
