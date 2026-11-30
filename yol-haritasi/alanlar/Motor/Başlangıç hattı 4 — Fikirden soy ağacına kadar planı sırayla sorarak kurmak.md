---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (4. parça)

Amaç: Fikirden soy ağacına kadar planı sırayla sorarak kurmak; plan bitince kod.

- [x] **17** bitti [ ] iken korunan yol kapısı denetlenmez: dosyalar:: korunan yoldaki madde onaysız kapanır [id:: mot-bas-17] ^mot-bas-17
  - bulundu:: [[Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-9|MOT-BAS-9]]
  - kanit:: test 377/377 OK (3 tam koşu; ilk koşuda 1 kararsız ERROR, adı yakalanamadı, tekrarlanmadı); tests.test_islem 22/22, yeni test_korunan_yol_bitti_kapisi düzeltmesiz FAIL, düzeltmeyle geçer; ruff temiz; mypy 48 dosya temiz
  - sade:: Henüz bitmemiş işte korunan yol kapısı da denetlensin.
- [x] **18** test_commit_kaniti_git_ile_dogrulanir kararsız: tam takımda bir kez 'kanıt tanınmadı' (commit SHA doğrulanmadı), tek başına geçer [id:: mot-bas-18] ^mot-bas-18
  - bulundu:: mot-bas-11
  - kanit:: test 378/378 (tam takım OK); git testleri 60/60 tekrar koşuda temiz; ruff/mypy temiz; dosya: tests/test_islem.py
  - sade:: Bir testin ara sıra düşmesinin nedeni bulunup giderilsin.
- [x] **19** Kanıt biçimi: hat.md önerdiği 'skill: kurulu <ad>, aday yok' kanıtı yh bitti'de tanınmıyor [id:: mot-bas-19] ^mot-bas-19
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: test 427/427 OK (test_skill_tara: önerilen kapanış kanıtı kanit.denetle ile ölçüm), ruff+mypy temiz; dosya: motor/yolharitasi/hat.py
  - sade:: Hat önerdiği kanıt biçimi, işi bitirirken geçerli sayılsın.
- [x] **20** benzer aşaması [arastirma] ag = kapali iken kapanamıyor: L boyut 5 depo + GitHub doğrulaması ister; iç taramayla kapanış yolu [id:: mot-bas-20] ^mot-bas-20
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: test 428/428 OK (yeni test_ag_kapali_ic_taramayla_kanitlanir), ruff+mypy temiz; dosya: motor/yolharitasi/fikir.py
  - sade:: Benzer yazılım aşaması, ağ kapalıyken de iç taramayla kapanabilsin.
- [x] **21** maddeler aşaması kilometre taşına bağlamıyor: yh ekle --kilometre yok, plan sonunda M1/M2 0/0 görünüyor [id:: mot-bas-21] ^mot-bas-21
  - boyut:: S
  - bulundu:: mot-kos-1i
  - kanit:: test 429/429 OK (yeni test_ekle_kilometre_bagi: kilometre_yuzde 0/1), ruff+mypy temiz; dosya: motor/yolharitasi/islem.py
  - sade:: Maddeler aşaması işleri kilometre taşına bağlasın, taşlar boş görünmesin.
- [x] **22** Çekirdek ölçüt: yarım projede ilk oturum doğru sıradaki işi buluyor mu, kaç token harcıyor (test) [id:: mot-bas-22] ^mot-bas-22
  - kabul:: örnek yarım kasada ilk oturumun sıradaki işi beklenen maddeyle eşleşir (test); ilk oturum girdi token'ı olaya yazılır ve gece raporunda görünür
  - boyut:: M
  - efor:: sonnet-medium
  - kaynak:: [[K-0076 Proje 6 ay sonra battıysa en olası sebep şu emek arayüz kabuğuna gitti]]
  - sade:: yh'nin yarım bir projede doğru işi bulup bulmadığı ve bunun kaça mal olduğu ölçülür
  - kanit:: test 586/586 OK (yeni tests/test_ilk_oturum_olcut.py: ilk oturum sıradaki BE-SES-2 olaya, girdi token'ı ilk_oturum_olcum olayına ve gece raporuna 'İlk oturum' satırı), ruff+mypy temiz; dosyalar: motor/yolharitasi/kanca.py, kos.py
- [x] **23** Sorgu düzeltmesi: MOT-BAS-2i 'gerçek ikinci projede baştan sona dener' diyor, kanıtı yapay test: s [id:: mot-bas-23] [dependsOn:: mot-bas-26] ^mot-bas-23
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
  - kanit:: ölçüm ikinci proje kopyası (scratchpad, projeye yazılmadı): yarim agac/amac/bosluk/mimari/backend/yapi/bulgular/ayikla/sira --uygula --tur hepsi çıkış 0, 599-2126 karakter; taban: test komutu yok, yazılmadı; tur tek soru (2 konu) + cevap; bitis iki kez 'bayat adım (2d, 2e, 2c)' ile bitmedi; 2i sade cümlesi kanıta uydu; yeni sorun MOT-BAS-27; commit yok
  - bulunan:: 3/3
- [x] **24** Yarım hat kanonik sıra tablosu: motor zincirinden tek tablo; yh-kur ve hat.md o sıraya, taban ağaçtan sonra [id:: mot-bas-24] ^mot-bas-24
  - kabul:: yarim.py SONRAKI zincirinden tek sıra tablosu; skills/yh-kur/SKILL.md ve hat.md bölümleri bu sırada; taban ağaçtan sonra; mimari.py 'Sıradaki' backend'e; test: belgedeki sıra == motor zinciri (K-0105, K-0106)
  - boyut:: M
  - efor:: sonnet-medium
  - kaynak:: [[K-0105 yh-kur skill'i yarım hattı eksik anlatıyor agac, amac --sor]]
  - sade:: Yarım projede adımların sırası tek yerde yazılır, belgeler ve motor aynı sırayı söyler.
  - kanit:: test 842/842 (py -3.12 unittest discover); ruff temiz; mypy temiz; dosya: tests/test_yarim_sira.py
- [x] **25** Yarım proje kurulumu düğümü: kurulum tek düğüm maddesi açar, yh yarim eylemleri --dugum yoksa onu kullanır [id:: mot-bas-25] ^mot-bas-25
  - kabul:: yarım projede kurulum 'Yarım proje kurulumu' maddesini açar; taban / bosluk / ayikla / sira / backend / yapi / bulgular --dugum verilmeden çalışır, sorun ve sorular o maddeye bağlanır (test)
  - boyut:: S
  - efor:: sonnet-medium
  - kaynak:: [[K-0103 Taban, boşluk, ayıklama, sıra, backend, yapı]]
  - sade:: Yarım projede kişi madde numarası uydurmaz; adımlar tek kurulum maddesine bağlanır.
  - kanit:: test: tests/test_yarim_kurulum_dugumu.py 3/3; tam takım koştu; ruff + mypy temiz; dosya: motor/yolharitasi/yarim.py, motor/yolharitasi/cli.py
- [x] **26** Yarım hat tek giriş: kurulum yarım projeyi görünce hattı haritaya yazar, kos sürer, onaylar tek turda [id:: mot-bas-26] [dependsOn:: mot-bas-24, mot-bas-25] ^mot-bas-26
  - kabul:: yarım projede /yh-kur sonrası hat adımları hat:: yarim maddeleri olarak haritada; yh kos sonraki ilk kişisiz yarım adımı verir; kişi gereken onaylar (amaç, taban komutları, bulgular, ayıklama) tek soru turunda; sorgula yarım hatta kendiliğinden çalışır, kişi ayrıca /yh-sorgula yazmaz (test: örnek yarım projede elle komut yok)
  - boyut:: L
  - efor:: sonnet-medium
  - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
  - sade:: Kurulumdan sonra analiz, sorgu ve yeni sıra kendiliğinden ilerler; kişi yalnız cevaplar.
  - [x] **26a** Zincir kaydı: her yarım adım girdi, çıktı ve özetini _durum/yarim.json'a yazar, sonraki oradan okur [id:: mot-bas-26a] ^mot-bas-26a
    - kabul:: her yarım adım kayda yazar, sonraki adım oradan okur; amaç değişince mimari, boşluk ve sıra bayat işaretlenir ve yeniden sıraya girer (test)
    - boyut:: M
    - efor:: sonnet-medium
    - kaynak:: [[K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok]]
    - sade:: Her adımın sonucu bir sonrakine geçer; önce gelen değişince sonrakiler yenilenir.
    - kanit:: test: tests/test_zincir.py 4/4; tam takım 858/858 OK; ruff ve mypy temiz; dosya: motor/yolharitasi/zincir.py
