---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (6. parça)

- [x] **14** Kurulu eklenti harita.html ve motoru bulamıyor (ENOENT ~/.vscode/harita): vsix harita dosyalarını ve motor yolunu taşır [id:: mot-hrt-14] ^mot-hrt-14
  - kabul:: vsix içinde extension/harita/* ve kaynak.json (motor yolu); eklenti önce kendi klasörüne bakar; depoda eski yol çalışır; test
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: eklenti/yh-harita/extension.js, motor/yolharitasi/vsix.py, tests/test_vsix.py
  - sade:: Kurulan harita paneli dosya bulamayıp hata veriyordu; artık gerekenleri yanında taşır
  - bulundu:: mot-hrt-3d
  - kanit:: test 800 koştu: 799 OK, 1 zaman testi (test_2000_madde 2,34 sn > 2 sn) yük altında; tek başına 2/2 OK; yeni tests/test_vsix.py 2 test (paket harita + kaynak.json, kurulu düzende node ile sayfa açılır); ruff temiz; mypy temiz / ölçüm: kurulu eklentide harita/harita.html ve kaynak.json var / dosya: eklenti/yh-harita/extension.js, motor/yolharitasi/vsix.py
