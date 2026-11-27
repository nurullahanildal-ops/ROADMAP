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
