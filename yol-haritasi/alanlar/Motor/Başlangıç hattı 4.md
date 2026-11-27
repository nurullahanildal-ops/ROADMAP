---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (4. parça)

- [x] **17** bitti [ ] iken korunan yol kapısı denetlenmez: dosyalar:: korunan yoldaki madde onaysız kapanır [id:: mot-bas-17] ^mot-bas-17
  - bulundu:: [[Başlangıç hattı 2#^mot-bas-9|MOT-BAS-9]]
  - kanit:: test 377/377 OK (3 tam koşu; ilk koşuda 1 kararsız ERROR, adı yakalanamadı, tekrarlanmadı); tests.test_islem 22/22, yeni test_korunan_yol_bitti_kapisi düzeltmesiz FAIL, düzeltmeyle geçer; ruff temiz; mypy 48 dosya temiz
- [x] **18** test_commit_kaniti_git_ile_dogrulanir kararsız: tam takımda bir kez 'kanıt tanınmadı' (commit SHA doğrulanmadı), tek başına geçer [id:: mot-bas-18] ^mot-bas-18
  - bulundu:: mot-bas-11
  - kanit:: test 378/378 (tam takım OK); git testleri 60/60 tekrar koşuda temiz; ruff/mypy temiz; dosya: tests/test_islem.py
- [ ] **19** Kanıt biçimi: hat.md önerdiği 'skill: kurulu <ad>, aday yok' kanıtı yh bitti'de tanınmıyor [id:: mot-bas-19] ^mot-bas-19
  - boyut:: S
  - bulundu:: mot-kos-1i
- [ ] **20** benzer aşaması [arastirma] ag = kapali iken kapanamıyor: L boyut 5 depo + GitHub doğrulaması ister; iç taramayla kapanış yolu [id:: mot-bas-20] ^mot-bas-20
  - boyut:: S
  - bulundu:: mot-kos-1i
- [ ] **21** maddeler aşaması kilometre taşına bağlamıyor: yh ekle --kilometre yok, plan sonunda M1/M2 0/0 görünüyor [id:: mot-bas-21] ^mot-bas-21
  - boyut:: S
  - bulundu:: mot-kos-1i
