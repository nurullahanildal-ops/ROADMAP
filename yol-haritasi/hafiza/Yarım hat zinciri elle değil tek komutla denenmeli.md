# Yarım hat zinciri elle değil tek komutla denenmeli

- Tarih: 2026-11-29

## Belirti
[soylendi] Adımlar tek tek testli olduğu halde yeni yarım projede amaç adımı ağaçtan önce düğüm istedi; cevaptan sonra yeniden koşan adımın yeni sorusu kapanmış tur maddesine takıldı

## Sebep
[soylendi] Her adım kendi testinde hazır harita ve düğümle denendi; sıranın kendisi (ağaçtan önce düğüm yok, cevap bayatlatıp yeni konu açar) hiç baştan sona koşulmadı

## Çözüm
[soylendi] yh yarim --hepsi gerçek proje kopyasında baştan sona koşuldu: amaç düğümsüz ertelenir, ağaç kurulumu bağlar; kapalı turdan sonra yeni konu sonraki tur maddesini açar

## Nasıl yakalanır
[soylendi] Yeni zincir adımı eklenince tests/test_yarim_hepsi.py GercekKomutTesti alanı olmayan taze projede hattı sonuna kadar koşar
