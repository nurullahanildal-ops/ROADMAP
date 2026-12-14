# Geçici deneme projesinin yer imi gerçek depoda gizlilik bulgusu üretir

- Tarih: 2026-12-04

## Belirti
[soylendi] test_gizlilik ve commit düğmesi depo sözcüğünü (surucu) kişisel bilgi sayıyor; paralel sınama da bu yüzden geçmiyor

## Sebep
[soylendi] uçtan uca deneme geçici klasörde 'Surucu' projesi açıp gerçek ~/.yolharitasi/yerimleri.jsonl'e yazdı; proje_adlari geçici yer imlerini varsayılan olarak öteki proje saydı

## Çözüm
[soylendi] proje_adlari gecici_dahil boşsa geçici yer imlerini yalnız taranan kök de geçiciyse sayar

## Nasıl yakalanır
[soylendi] gizlilik bulgusundaki terimi yerimleri.jsonl'de ara; kok alanı Temp altındaysa deneme kalıntısıdır
