# Yavaş testler gündüz koşusunda görünmez

- Tarih: 2026-12-06

## Belirti
[soylendi] Tam takım kırık: 4 test düştü (S-0095); hepsi YH_YAVAS_TEST ile koşan yavaş testlerdi, gündüz koşusunda atlandığı için kırık geç fark edildi

## Sebep
[soylendi] kod_kapisi her madde için bütün kod kapılarını yeniden taradı (2000 maddede süre sınırı aşıldı); test_oto_genislik iş parçacığında yanlış ayar nesnesi (a yerine self.a) kullandı

## Çözüm
[soylendi] sira.py: baslangic_plani ve aktif kod kapıları harita başına önbellekli; test self.a ile kapatıyor. Sıra / kapı koduna dokunan iş YH_YAVAS_TEST=1 ile ilgili yavaş testleri de koşar

## Nasıl yakalanır
[soylendi] sira.py ya da kos.py değişince YH_YAVAS_TEST=1 py -3.12 -m unittest tests.test_oto_genislik_77c tests.test_hiz_75b tests.test_haritaveri_ayrinti
