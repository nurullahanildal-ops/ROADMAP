# Miras alınan test sınıfına eklenen test alt sınıfta da koşar

- Tarih: 2026-12-03

## Belirti
Yeni test kendi dosyasında yeşil, tam testte başka dosyanın alt sınıfında belirlenimci kırmızı

## Sebep
test_yuva_ozet_77a EsDonguTesti'ni miras alıyor; sahte işçisi yalnız kendi testinde kurulan alana dayanıyor

## Çözüm
Yeni testi ayrı alt sınıfa koy, miras gelen testleri None yap; ya da miras alan dosyada None ile kapat

## Nasıl yakalanır
grep -rn 'EsDonguTesti\|(e71\.' tests/ ; yeni testten sonra tam test koş
