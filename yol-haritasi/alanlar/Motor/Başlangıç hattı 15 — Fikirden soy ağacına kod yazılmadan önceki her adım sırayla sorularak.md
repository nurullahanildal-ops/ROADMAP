---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (15. parça)

- [x] **114** Gizlilik: ters bölü testinde makineye özel kök yolu tarafsız örnekle değiştirilir [id:: mot-bas-114] ^mot-bas-114
  - kabul:: tests.test_gizlilik temiz; ters bölü testi aynı davranışı sınar
  - efor:: sonnet-low
  - dosyalar:: tests/test_heredoc_ters_bolu_85.py
  - sade:: Depodaki testte kişinin bilgisayarındaki klasör yolu geçmez.
  - bulundu:: mot-hrt-45
  - kanit:: test 2070/2070 (tam takım); ruff temiz; mypy temiz; tests.test_gizlilik temiz (önceden tek kırmızı test); dosya: tests/test_heredoc_ters_bolu_85.py
- [x] **115** Önlem: Mock'lanan modül özniteliği tarayıcı korumasını deler [id:: mot-bas-115] ^mot-bas-115
  - oncelik:: P1
  - ders:: Mock'lanan modül özniteliği tarayıcı korumasını deler
  - kaynak:: ders Mock'lanan modül özniteliği tarayıcı korumasını deler
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 2112/2112 (yeni 5/5) · dosya: tests/test_tarayici_korumasi_115.py · ruff temiz
- [x] **116** Önlem: Paralel iş ağacında ana kök denetimi işi görmez [id:: mot-bas-116] ^mot-bas-116
  - oncelik:: P1
  - ders:: Paralel iş ağacında ana kök denetimi işi görmez
  - kaynak:: ders Paralel iş ağacında ana kök denetimi işi görmez
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: test 2113/2113 OK; dosya: motor/yolharitasi/esdongu.py; dosya: tests/test_paralel_guvence_78.py (test_dal_farki_okunamazsa_birlesmez, düzeltmesiz düşüyor); ruff temiz, mypy temiz
- [x] **117** Şerit simülasyonu için yh komutu (cli bağlantısı) [id:: mot-bas-117] ^mot-bas-117
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py
  - sade:: Plan aşamasında şerit hesabını kişi tek komutla görebilsin.
  - bulundu:: mot-bas-111a
  - oncelik:: P3
  - kanit:: test 2154/2154 OK; test_serit 15/15 (test_kisayol_komut: yh serit = kos plan --serit çıktısı); ruff temiz; mypy 129 dosya temiz; dosya: motor/yolharitasi/cli.py
- [x] **118** Önlem: Miras alınan test sınıfına eklenen test alt sınıfta da koşar [id:: mot-bas-118] ^mot-bas-118
  - oncelik:: P1
  - ders:: Miras alınan test sınıfına eklenen test alt sınıfta da koşar
  - kaynak:: ders Miras alınan test sınıfına eklenen test alt sınıfta da koşar
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
  - kanit:: dosya: tests/test_miras_onlem_118.py · test 2/2 · ruff temiz · mypy 129 dosya temiz · not: tam testte test_paralel_guvence_78 yük altında kararsız (tek başına 12/12 yeşil), maddeyle ilgisiz
  - bulunan:: 0/1
