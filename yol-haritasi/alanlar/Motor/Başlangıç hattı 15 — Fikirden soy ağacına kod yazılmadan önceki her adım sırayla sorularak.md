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
