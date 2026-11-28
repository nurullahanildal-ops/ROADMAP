---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (5. parça)

- [x] **26b** Hat maddeleri: kurulum, yarım proje maddesinin altına kanonik sırayla hat:: yarim maddeleri açar [id:: mot-bas-26b] ^mot-bas-26b
  - ust:: mot-bas-26
  - kabul:: örnek yarım projede kurulumdan sonra adımlar haritada madde; kişisiz adım doğrulaması 'Claude: <komut>'; yh kos sonraki ilk adımı verir, elle komut yok (test)
  - boyut:: M
  - efor:: sonnet-medium
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Kurulumdan sonra yarım proje adımları haritada iş olarak durur, koşu onları sürer.
  - kanit:: test: tests/test_yarim_hat_maddeleri.py 3/3; tüm paket 866 test OK; ruff + mypy temiz
- [x] **26c** Tek onay turu: amaç, taban komutları, mimari bulgular, ayıklama ve araç önerileri tek turda sorulur [id:: mot-bas-26c] ^mot-bas-26c
  - ust:: mot-bas-26
  - kabul:: kişi gereken bütün onaylar tek soru turunda; cevapsız onay kod kapısını kapalı tutar, öteki kişisiz adımlar sürer; cevap gelince zincir kaldığı yerden sürer (test)
  - boyut:: M
  - efor:: opus-high
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Kişiye gereken sorular dağınık değil, tek seferde sorulur.
  - kanit:: test 882/882 geçti (Ran 882 tests OK); test 16/16 tests/test_onaytur.py; ruff temiz, mypy temiz; dosya: motor/yolharitasi/onaytur.py
- [x] **26d** Sorgu kendiliğinden: mimariden sonra sorgula tara, paket, bulgu, uygula zincirde adım olur [id:: mot-bas-26d] ^mot-bas-26d
  - ust:: mot-bas-26
  - kabul:: yarım projede /yh-sorgula yazılmadan sorgu kaydı oluşur, anlam bulguları tek onay turuna girer; açık KRİTİK varken kod kapısı kapalı (test)
  - boyut:: M
  - efor:: opus-high
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Kurulumdan sonra kararlar kendiliğinden sorgulanır; ayrıca komut yazılmaz.
  - kanit:: test 888/888 (unittest discover; tests/test_sorgu_zincir.py 6/6: sorgu kaydı kişi komutu olmadan, anlam soruları tek onay turunda, açık KRİTİK kod kapısını kapatır) · ruff temiz · mypy temiz · dosya: tests/test_sorgu_zincir.py
- [ ] **26e** Araç denetimi adımı: zincirde sorgudan sonra çalışır, önerileri tek onay turuna verir [id:: mot-bas-26e] [dependsOn:: ekl-kur-6d] ^mot-bas-26e
  - ust:: mot-bas-26
  - kabul:: yarım zincirde sorgudan sonra araç denetimi çalışır; kapat / koru / ekle önerileri tek onay turunda (test)
  - boyut:: S
  - efor:: sonnet-medium
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Yarım projede gereksiz araçlar zincirin içinde bulunur ve sorulur.
- [ ] **26f** Bitiş kartı: amaç, mimari bulgular, kararlar, yeni sıra, araç değişiklikleri ve harcanan token tek kartta [id:: mot-bas-26f] ^mot-bas-26f
  - ust:: mot-bas-26
  - kabul:: zincir bitince ≤ 2 KB tek kart, yh devir ile aynı biçim; harcanan token ölçümden (test)
  - boyut:: S
  - efor:: opus-high
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Yarım proje analizi bitince kişi tek kartta neyin bulunduğunu ve sırada ne olduğunu görür.
