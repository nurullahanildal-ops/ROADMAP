---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (4. parça)

Amaç: Projenin her ayrıntısını tek panelde görmek: nerede kaldık, sırada ne var.

- [x] **12** Durumlar yazıyla: süzgeç, renk anahtarı ve ayrıntıda sembol yerine Tamamlanan, Devam eden, Yarım kalan, Sırada [id:: mot-hrt-12] ^mot-hrt-12
  - kabul:: kokpit.js tek durum adı tablosu: x Tamamlanan · / Devam eden · / (kos ya da açık oturum üzerinde değil) Yarım kalan · boş Sırada · ? Soru bekleyen · ! Engelli · - İptal edilen; 'Tüm durumlar' seçicisi, renk anahtarı, ayrıntı çekmecesi ve metro çekmecesi bu adı yazar (çıplak '☑ x' kalmaz, sembol adın yanında durabilir); MIKON metinleri aynı tablodan; yarım ayrımı haritaveri'den ([/] madde kos canlı maddesi değilse yarim: true); süzgeçte Yarım kalan ayrı seçenek; test: seçici metinleri, renk anahtarı, yarım ayrımı
  - boyut:: M
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: harita/kokpit.js, motor/yolharitasi/haritaveri.py, tests/test_harita_suzgec.py, tests/test_haritaveri.py
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Haritada işin durumu işaretle değil kelimeyle yazar: tamamlanan, devam eden, yarım kalan
  - bulundu:: mot-hrt-5c
  - kanit:: test 622/622; ruff ve mypy temiz; dosya: harita/kokpit.js
- [x] **8a** Plan yürütücü ve sinir ağı maddelerine düz açıklama (MOT-KOS, MOT-AG; ~62 madde) [id:: mot-hrt-8a] ^mot-hrt-8a
  - ust:: mot-hrt-8
  - kabul:: yh sade eksik --n 300 çıktısında MOT-KOS ve MOT-AG maddesi 0; her cümle tek, ≤ 90 karakter, kod / dosya adı yok, ne işe yaradığını söyler; yh sade yaz ile toplu yazılır
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/alanlar/Motor/Plan yürütücü.md,yol-haritasi/alanlar/Motor/Plan yürütücü 2.md,yol-haritasi/alanlar/Motor/Plan yürütücü 3.md,yol-haritasi/alanlar/Motor/Plan yürütücü 4.md,yol-haritasi/alanlar/Motor/Plan yürütücü 5.md,yol-haritasi/alanlar/Motor/Plan yürütücü 6.md,yol-haritasi/alanlar/Motor/Sinir ağı.md
  - sade:: Plan yürütücü ve sinir ağı işlerinin her birine kod bilmeyenin anlayacağı açıklama yazılır
  - kanit:: ölçüm: 62 madde yazıldı, kalan eksik 0
- [x] **8b** Başlangıç hattı, sorgu ve çekirdek maddelerine düz açıklama (MOT-BAS, MOT-SRG, MOT-CEK; ~66 madde) [id:: mot-hrt-8b] [dependsOn:: mot-hrt-8a] ^mot-hrt-8b
  - ust:: mot-hrt-8
  - kabul:: yh sade eksik --n 300 çıktısında MOT-BAS, MOT-SRG, MOT-CEK maddesi 0; her cümle tek, ≤ 90 karakter, kod / dosya adı yok, ne işe yaradığını söyler; yh sade yaz ile toplu yazılır
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/alanlar/Motor/Başlangıç hattı.md,yol-haritasi/alanlar/Motor/Başlangıç hattı 2.md,yol-haritasi/alanlar/Motor/Başlangıç hattı 3.md,yol-haritasi/alanlar/Motor/Başlangıç hattı 4.md,yol-haritasi/alanlar/Motor/Sorgu.md,yol-haritasi/alanlar/Motor/Çekirdek.md
  - sade:: Başlangıç, arama ve çekirdek işlerinin her birine anlaşılır açıklama yazılır
  - kanit:: ölçüm: yh sade eksik --n 300 çıktısında MOT-BAS, MOT-SRG, MOT-CEK maddesi 0 (66 madde yh sade yaz ile yazıldı, hepsi ≤ 90 karakter)
- [x] **8c** Görünüm, beyin, eklenti ve yayın maddelerine düz açıklama (MOT-GOR, MOT-BEY, EKL-KUR, YAY-HER; ~85 madde) [id:: mot-hrt-8c] [dependsOn:: mot-hrt-8b] ^mot-hrt-8c
  - ust:: mot-hrt-8
  - kabul:: yh sade eksik --n 300 çıktısı 'eksik 0 madde'; her cümle tek, ≤ 90 karakter, kod / dosya adı yok, ne işe yaradığını söyler; yh sade yaz ile toplu yazılır
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/alanlar/Motor/Bilgi katmanı ve görünüm.md,yol-haritasi/alanlar/Motor/Bilgi katmanı ve görünüm 2.md,yol-haritasi/alanlar/Motor/Bilgi katmanı ve görünüm 3.md,yol-haritasi/alanlar/Motor/Beyin ve devir.md,yol-haritasi/alanlar/Motor/Beyin ve devir 2.md,yol-haritasi/alanlar/Eklenti/Eklenti ve kurulum.md,yol-haritasi/alanlar/Yayın/Herkese açık sürüm.md,yol-haritasi/alanlar/Yayın/Herkese açık sürüm 2.md,yol-haritasi/alanlar/Yayın/Herkese açık sürüm 3.md
  - sade:: Görünüm, hafıza, eklenti ve yayın işlerinin her birine anlaşılır açıklama yazılır
  - kanit:: test: 627 test OK; yh sade eksik --n 300 = eksik 0 madde (85 madde yazıldı, her cümle ≤ 90 karakter); dogrula 0 hata
- [x] **8d** Her yan dala bir amaç cümlesi, son doğrulama ve 10 örneği kişiye sorma [id:: mot-hrt-8d] [dependsOn:: mot-hrt-8c] ^mot-hrt-8d
  - ust:: mot-hrt-8
  - kabul:: Amaç: satırı olmayan 9 alan notuna (26 nottan) tek cümle amaç eklenir (alan kodu başına aynı cümle, ≤ 90 karakter, kod yok); grep -L '^Amaç:' yol-haritasi/alanlar/*/*.md boş; yh dogrula sade uyarısı 0; rastgele 10 madde sade cümlesi yh sor --kisiye ile kişiye sorulur
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/alanlar/Motor,yol-haritasi/alanlar/Eklenti,yol-haritasi/alanlar/Yayın
  - sade:: Her iş kolunun ne için var olduğu tek cümleyle yazılır, örnekler kişiye onaylatılır
  - soru:: Rastgele 10 maddenin düz açıklaması anlaşılır mı? (1) İlk oturumda yh kendini tanıtır ve yapılacak ilk adımı söyler (2) Zincirde bağlam ve iş ölçümü okunur, doluluk eşiği gerçekten çalışır. (3) Zincir bir yerde sürerken ikinci bir zincir başlamaz, iki hesap aynı işi yapmaz. (4) Aynı hata tekrar edince ders yazılır ve sonraki işe hatırlatılır (5) Harita ekranı yolu soldan sağa gösterir, ilerlemeyi renkle okutur. (6) Yeni işleri önce kırığı onaracak, sonra yarımları bitirecek şekilde sıralar. (7) Henüz bitmemiş işte korunan yol kapısı da denetlensin. (8) Soru sorunca sistem niyeti anlar ve uygun cevabı verir. (9) Kokpitteki Devir satırı eski kalmasın, şu anki sürdürme komutunu göstersin (10) Türkçe ve İngilizce tanıtım yazısı, ne işe yaradığını ve kurulumu anlatır. Anlaşılmayan numaraları yaz.
  - oneri:: Hepsi anlaşılır
  - karar:: K-0090
  - kanit:: kişi: 10 sade cümle anlaşılır (K-0090) / grep -L '^Amaç:' alanlar boş / dogrula sade uyarısı 0, 0 hata
