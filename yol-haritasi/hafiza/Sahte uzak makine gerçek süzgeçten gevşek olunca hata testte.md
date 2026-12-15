# Sahte uzak makine gerçek süzgeçten gevşek olunca hata testte görünmez

- Tarih: 2026-12-08

## Belirti
[soylendi] EKO-KTL-3c testleri geçti, gerçek laptop denemesinde 4 madde 'uzak git argümanı güvenli değil: git@gitea:…' ile kaldı

## Sebep
[soylendi] Testteki sahte ssh_git, gerçek _GUVENLI süzgecine ek olarak git@gitea:\S+ desenine izin veriyordu; gerçek süzgeç @ içermiyordu

## Çözüm
[soylendi] Sahte makine gerçek süzgeci aynen kullanır (ek istisna yok); @ sözcük içinde serbest bırakıldı. FETCH_HEAD yerine adlı ref (makinenin kendi eşitleme görevi FETCH_HEAD'i ezer)

## Nasıl yakalanır
[soylendi] Sahte uzak / sahte kabuk yazarken gerçek fonksiyonun doğrulamasını çağır, kopyalama; ağ işi gerçek denemeyle kapanır
