# makine:: alanı uzak yuvada okunur ama yh dogrula tanımıyor

- Tarih: 2026-12-05

## Belirti
EKO dallarına makine:: yazınca yh dogrula 150 'bilinmeyen alan: makine' uyarısı verdi

## Sebep
uzak_yuva.madde_engeli ve yh ikinci --makine makine:: kullanıyor; bicim.BILINEN_ALANLAR listesinde makine ve gerek yok; alan üstten miras da alınmıyor (yalnız maddenin kendi alanı)

## Çözüm
plan aşamasında makine:: yazılmaz, dağılım TASARIM §32'de; EKO-GIT-5a BILINEN_ALANLAR'a makine ve gerek ekler, mirası kurar, sonra dağılımı yazar. Çoklu değer 'desktop, laptop' (ikisi diye makine adı yok)

## Nasıl yakalanır
yh dogrula sonunda 'bilinmeyen alan: makine' uyarısı
