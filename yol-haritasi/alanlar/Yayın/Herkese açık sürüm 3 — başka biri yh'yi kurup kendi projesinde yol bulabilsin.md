---
tur: alan
kategori: "[[Yayın]]"
kod: YAY-HER
kilometre: "[[v0.1 Özel yetenek reposu]]"
kaynak: "[[00 Proje Tanıtımı]]"
---
# Herkese açık sürüm (3. parça)

Amaç: başka biri yh'yi kurup kendi projesinde yol bulabilsin; herkese açık sürüm (§22.6; Y9).

- [x] **3** Yeni temiz repo (K-0018): yetenek bitince tek temiz commit; aynı sürüm ikinci projeye temiz commitle kurulur, ikinci proje /yh ile sürer [id:: yay-her-3] [dependsOn:: yay-her-2, yay-her-5] ^yay-her-3
  - kaynak:: [[F-0004 İkinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i]]
  - soru:: YAY-HER-3 son parça: RoadMapSkill 8b1326c sürümü ikinci projeye kurulsun mu? İkinci projenin deposuna yazma + orada commit gerekiyor (orada commit'lenmemiş iş var).
  - sorun:: [[S-0008 YAY-HER-3 kişi onayı bekliyor (kapı kişi kategoris]]
  - karar:: [[K-0054 son parça RoadMapSkill 8b1326c sürümü ikinci projeye kurulsun]]
  - onay:: kisi
  - secenek:: önce kişi dalı inceler, birleştirir, ağaç temiz + test yeşil olur; sonra o commit git archive ile C:\Projeler\yh'ye tek commit; ikinci proje kurulumu ayrı maddede kişi commit'iyle (öneri)
  - secenek:: şimdiki HEAD (fff7f00, commit'lenmemişler hariç) git archive ile yeni repoya; ikinci proje sonra
  - secenek:: şimdiki ağaç (commit'lenmemişler dahil) yeni repoya, ikinci projeye de şimdi kur + commit
  - oneri:: şimdi kur: yh-kur salt okuma keşif, plan, kişi onayıyla tek commit
  - secenek:: şimdi kur: yh-kur salt okuma keşif, plan, kişi onayıyla tek commit
  - secenek:: şimdilik bekle; 1d gizlilik denetimine geç
  - kanit:: kişi: K-0053, K-0054 onay / ölçüm: 2 depoda tek temiz commit, ağaç temiz; ikinci projede aynı sürümle harita üretildi, yeni motorla dogrula temiz (SHA'lar MOT-CEK-5'te)
  - bulunan:: 3/3
  - sade:: Her şey bitince depo temiz tek kayıtla yeniden başlatılır.
- [x] **4** baglayicilar/<proje>/ klasörü ve .yolharitasi.toml eski motor adı genel adaptör adına çevrilir (TASARIM artık dosya-adaptörü diyor) [id:: yay-her-4] ^yay-her-4
  - bulundu:: [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2c|YAY-HER-2c]]
  - soru:: YAY-HER-4 kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: [[S-0007 YAY-HER-4 kişi onayı bekliyor (kapı kişi kategoris]]
  - karar:: [[K-0025 Kişi onayı bekliyor — Bağlayıcı klasör ve ayardaki eski motor adı]]
  - onay:: kisi
  - kabul:: baglayicilar/ içinde ikinci proje yok, genel örnek var; ikinci projede bağlayıcı + .yolharitasi.toml yolu; ikinci projede /yh çalışır; test
  - kanit:: test 187/187; ruff + mypy temiz; dogrula 0 hata; baglayicilar/ornek/dosya.toml genel örnek (ad yok, bekçi OK); ikinci projede .yolharitasi.toml motor=komut + [uyarla.tasinacak] 4 bölüm, ölçüm: yh sor dosya_nerede adaptör hatası yok, ikinci projede dogrula temiz; kişi: Edit izni 2026-11-26
  - sade:: Bağlayıcı klasör ve ayardaki eski motor adı genel adla değiştirilir.
- [x] **5** Kasada kalan proje adı geçişleri (46: madde başlıkları, kanıtlar, Roadmap, _durum) genel ada; bekçi testi kasayı da kapsar (K-0020) [id:: yay-her-5] ^yay-her-5
  - kabul:: git grep ile yasak proje adı 0 (kasa dahil); test_bekci kasayı tarar
  - boyut:: S
  - oncelik:: P1
  - bulundu:: [[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-2e|YAY-HER-2e]]
  - soru:: YAY-HER-5 kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: [[S-0009 YAY-HER-5 kişi onayı bekliyor (kapı kişi kategoris]]
  - karar:: [[K-0031 Kişi onayı bekliyor — Notlarda kalan başka proje adları genel ada]]
  - onay:: kisi
  - kanit:: test 191/191 OK; ruff + mypy temiz; dogrula 0 hata; git grep -i (izlenmeyen dahil) 0 eşleşme; tests/test_bekci.py kasayı tarar (yol-haritasi/ ATLA_DIZIN'den çıktı, Roadmap + olaylar.jsonl kapsamda, ters denemede kasadaki adı yakaladı); alan notları, K-0031, devir, gece_raporu, kos_devret.log genel ad (ikinci proje); kos_taban'dan kapalı yay-her-2h tabanı silindi; Roadmap/SIMDI/canvas yh uret ile yenilendi
  - sade:: Notlarda kalan başka proje adları genel ada çevrilir, test kasayı da bakar.
- [x] **6** Kasa bekçisi kırmızı: K-0031 karar notunun cevabında yasak proje adı geçiyor (test_kasa_temiz.test_ad_yok) [id:: yay-her-6] ^yay-her-6
  - bulundu:: [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1o|MOT-BAS-1o]]
  - soru:: YAY-HER-6 kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: [[S-0010 YAY-HER-6 kişi onayı bekliyor (kapı kişi kategoris]]
  - karar:: [[K-0037 Kişi onayı bekliyor — Kasa denetiminin yasak ad yüzünden kırılması]]
  - onay:: kisi
  - kanit:: test 191/191 OK (test_kasa_temiz 3/3); kasada yasak ad eşleşmesi 0; K-0031 cevabı zaten nötr (YAY-HER-5 sırasında temizlenmiş), dosya değişmedi
  - sade:: Kasa denetiminin yasak ad yüzünden kırılması giderilir.
- [x] **7** Kalan py -3.12 yerleri: kur.py, commands/yh-yapilanlar.md ve yh-tumyapilanlar.md, yh.py / yh_kanca.py belge satırı, kos paket satırı (yh = …) çok platform başlatıcıya geçer [id:: yay-her-7] ^yay-her-7
  - efor:: sonnet-low
  - sade:: Kalan kurulum ve komut metinleri de Linux ve Mac'te çalışacak başlatıcıya geçer.
  - bulundu:: yay-her-1e
  - soru:: YAY-HER-7 kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: S-0023
  - karar:: K-0092
  - onay:: kişi 2026-11-28: onay: yap (K-0092)
  - kanit:: test 793/793 OK (1 atlandı) stdin açık; ruff + mypy temiz; 6 dosyada py -3.12 kalmadı; kos paket satırı kur_kullanici.baslatici ile aynı (yeni test); commit yok (kişiye sorulacak)
- [x] **8** Tam test takımı stdin açıkken kur_kullanici statusLine sorusunda (input) bekler; testler input'u kapatmalı [id:: yay-her-8] ^yay-her-8
  - kabul:: py -3.12 -m unittest discover stdin açıkken (terminal) beklemeden biter
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: tests/test_kaldir.py, kur_kullanici.py
  - sade:: Testler kişiye soru sormadan, girdi beklemeden biter.
  - kilometre:: [[v0.1 Özel yetenek reposu]]
  - bulundu:: yay-her-1l
  - soru:: YAY-HER-8 kişi onayı bekliyor (kapı: kişi kategorisi); verilirse maddeye `onay:: kisi` yazılır
  - sorun:: S-0026
  - karar:: K-0091
  - onay:: kişi 2026-11-28: onay: yap (K-0091)
  - kanit:: test 792/792 OK (1 atlandı) stdin açık boruyla 109 sn; eski test aynı koşulda 20 sn sonra bekliyordu; ruff + mypy temiz; commit yok (kişiye sorulacak)
