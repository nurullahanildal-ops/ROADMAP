# Onay turunda imzalı liste değişince konu sonsuza dek bekler

- Tarih: 2026-11-30

## Belirti
[soylendi] yh cevap TUR hepsi her seferinde '0 uygulandı, 1 kaldı; liste sorulduktan sonra değişti'; yarım hat kod kapısına varmaz

## Sebep
[soylendi] aynı turda önce uygulanan konu (toplama git'i değiştirir) sonraki konunun (ayıklama) liste imzasını bozar; konu bekliyor kalır, kimse güncel listeyle yeniden sormaz

## Çözüm
[soylendi] kişinin gördüğü listeyi (gosterilen::) sakla, gördüğü kaleme kararı uygula, yeni kalemi yeniden sor; toplama / bulgular için eski soruyu kapatıp güncel listeyi yeni konu yap (onaytur.yeniden_sor)

## Nasıl yakalanır
[soylendi] dal + commit'siz iş olan projede yh yarim --hepsi + yh cevap döngüsü birkaç turda bitmeli (tests/test_yarim_dagnik_uctan_uca.py)
