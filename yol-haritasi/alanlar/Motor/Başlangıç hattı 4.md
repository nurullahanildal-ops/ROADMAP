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
