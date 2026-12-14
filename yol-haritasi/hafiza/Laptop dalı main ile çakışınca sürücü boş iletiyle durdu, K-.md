# Laptop dalı main ile çakışınca sürücü boş iletiyle durdu, K-0337 iki karara verilmişti

- Tarih: 2026-12-07

## Belirti
[soylendi] Laptop koşusu 'DUR ekip: origin/main önceki işin üstüne birleşmedi (çakışma): ; elle çöz' ile her devrette durdu; 18 commit main'e girmedi, masaüstü laptopta biten EKO-GIT-8'i yeniden sıraya aldı

## Sebep
[soylendi] dal_ac yalnız stderr'i yazıyordu (git çakışan dosyaları stdout'a basar). Laptop dalı main'e alınmadan iki makine ayrı ayrı karar açtı: K-0337 iki farklı karara verildi, K-0336 add/add çakıştı

## Çözüm
[soylendi] dal_ac abort öncesi diff --diff-filter=U ile çakışan dosyaları yazar (29c952e7, test). Çakışma laptopta çözüldü: main'in K-0337'si kaldı, laptopunki K-0338 oldu; sonra masaüstünde yh ekip al sina + birlestir (3364 test geçti), main itildi

## Nasıl yakalanır
[soylendi] yh kos durum 'son çıkış: DUR ekip: ... birleşmedi' ya da yh ekip al çıktısında ÇAKIŞMA; kararlar/ altında aynı K numarasıyla iki dosya
