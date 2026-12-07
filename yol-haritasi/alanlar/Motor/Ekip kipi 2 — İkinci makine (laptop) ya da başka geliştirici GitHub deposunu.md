---
tur: alan
kategori: "[[Motor]]"
kod: MOT-EKP
---
# Ekip kipi — her makine GitHub klonundan bağımsız geliştirici (2. parça)

- [x] **10** Bırakılmış iş ve takılan sürücü kendiliğinden geçilir [id:: mot-ekp-10] ^mot-ekp-10
  - kabul:: Öteki makinede koşu yoksa 30 dk sonra alan engeli kalkar, 2 saat iz yoksa madde devralınır; takılan sürücüyü devret kapatıp yenisini başlatır; birleşmemiş dal ve bekleyen sürücü korunur
  - efor:: opus-high
  - oncelik:: P1
  - dosyalar:: motor/yolharitasi/ekip_terk.py, motor/yolharitasi/ekip.py, motor/yolharitasi/ekip_kos.py, motor/yolharitasi/sahiplik.py, motor/yolharitasi/kos.py, tests/test_ekip_terk.py
  - dogrulama:: py -3.12 -m unittest tests.test_ekip_terk
  - kaynak:: kişi isteği 2026-12-07: koşu başlamıyorsa denetim ve zorla otomatik olsun
  - sade:: Koşu takılırsa ya da öteki makine işi bıraktıysa sistem bunu kendisi çözer
  - kanit:: test 533/533 (tests/test_ekip_terk.py ve ekip, kos, sahiplik testleri) · dosya: motor/yolharitasi/ekip_terk.py · ruff/mypy temiz
