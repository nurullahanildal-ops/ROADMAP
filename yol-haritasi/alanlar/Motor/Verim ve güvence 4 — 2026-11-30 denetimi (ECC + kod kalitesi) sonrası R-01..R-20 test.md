---
tur: alan
kategori: "[[Motor]]"
kod: MOT-VRM
efor: sonnet-medium
---
# Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (4. parça)

- [x] **10** Pencere testi geçici klasör silinirken dosya kilidine takılmasın [id:: mot-vrm-10] ^mot-vrm-10
  - kabul:: geçici klasör temizliği kilit hatasında testi kırmaz; konsol kod sayfası savı aynı; tek ve tam koşuda yeşil
  - boyut:: S
  - efor:: sonnet-medium
  - oncelik:: P2
  - dosyalar:: tests/test_pencere.py
  - sade:: Tam test koşusunda bir test, yarış yüzünden ara sıra boşuna kırılmaz.
  - bulundu:: mot-vrm-2c
  - kanit:: test 1536/1536 tam takım (320 sn) · tests.test_pencere tek başına 3 kez yeşil · ölçüm: depo dosya karmaları tam takım öncesi = sonrası (değişen 0) · dosya: tests/test_pencere.py
- [x] **12** TASARIM §26.1 token tavanı satırı K-0185'e uysun (2,5 M uyar, durdurma yok) [id:: mot-vrm-12] ^mot-vrm-12
  - efor:: sonnet-medium
  - sade:: Tasarım belgesi 'tavan yok' diyor; artık 2,5 M'de uyarı var, belge güncellensin.
  - bulundu:: mot-vrm-2d
  - kanit:: dosya: docs/TASARIM.md §26.1 'Token tavanı yok (K-0179)' yerine 'uyarı, durdurma yok (K-0185)' 2,5 M, UYARI satırı, tavan alanı; kos.py TOKEN_TAVANI=2_500_000 ile uyumlu
- [x] **5d** J geçişini sorgula tara'ya bağla (GECISLER, test_sorgu_tara A–J, sorgu_uygula ONERI, reference/sorgula.md) [id:: mot-vrm-5d] ^mot-vrm-5d
  - ust:: mot-vrm-5
  - kabul:: yh sorgula tara J sayımını gösterir; test_sorgu_tara A–J; tam test yeşil (test)
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_tara.py, motor/yolharitasi/sorgu_uygula.py, tests/test_sorgu_tara.py, skills/yh/reference/sorgula.md
  - sade:: Belge ve dizin denetimi sorgu taramasıyla kendiliğinden çalışır.
  - bulundu:: mot-vrm-5b
  - kanit:: test 25/25 tests.test_sorgu_tara+test_sorgu_tara_j; ruff temiz; mypy temiz; tam test 1613 koşu, tek hata test_baslatici PreCompact (önceden var, hooks.json bu işin dışında)
- [x] **13** Olay arşivini bağla: yh komutu ya da kos sonunda eşik aşınca arsivle; sık okuyanlar arsiv=False [id:: mot-vrm-13] ^mot-vrm-13
  - efor:: sonnet-medium
  - sade:: Arşiv hazır ama henüz kendiliğinden çalışmıyor; bir komuta bağlanmalı.
  - bulundu:: mot-vrm-9c
  - kanit:: test: tests/test_olay_arsiv.py 2 yeni test (arsivle_gerekirse eşik, oku_son canlı→arşiv); tam takım 1615 test, tek hata test_baslatici PreCompact (önceden var, bu işle ilgisiz); ruff temiz; mypy temiz; dosya: motor/yolharitasi/olay.py, cli.py, kos.py, guvenlik.py, koruma.py
- [x] **14** Sorgu düzeltmesi: K-0179 hâlâ 'sayısal eşik YOK (ERTELENDİ)' diyor; K-0185 bugün 2,5 M'de uyar, du [id:: mot-vrm-14] ^mot-vrm-14
  - kaynak:: K-0189
  - efor:: sonnet-medium
  - kanit:: dosya: yol-haritasi/kararlar/K-0179 Denetim K6 görev başına token tavanı ne olsun.md (K-0185 ile güncellendi notu eklendi, LF)
