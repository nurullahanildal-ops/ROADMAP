# Miras alınan test sınıfına eklenen test alt sınıfta da koşar

- Tarih: 2026-12-03

## Belirti
[soylendi] Yeni test kendi dosyasında yeşil, tam testte başka dosyanın alt sınıfında belirlenimci kırmızı

## Sebep
[soylendi] test_yuva_ozet_77a EsDonguTesti'ni miras alıyor; sahte işçisi yalnız kendi testinde kurulan alana dayanıyor

## Çözüm
[soylendi] Yeni testi ayrı alt sınıfa koy, miras gelen testleri None yap; ya da miras alan dosyada None ile kapat

## Nasıl yakalanır
[soylendi] grep -rn 'EsDonguTesti\|(e71\.' tests/ ; yeni testten sonra tam test koş
