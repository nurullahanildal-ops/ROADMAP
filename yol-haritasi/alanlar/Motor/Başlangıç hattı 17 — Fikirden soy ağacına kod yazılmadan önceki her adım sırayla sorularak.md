---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (17. parça)

- [ ] **130** Aynı güvenlik bulgusu iki adımda iki kez sorun açıyor (mimari/backend S-0003..12, güvenlik taraması S-0013..22) [id:: mot-bas-130] ^mot-bas-130
  - kabul:: güvenlik taraması aynı belirtili açık sorunu bulursa yenisini açmaz, var olanı günceller; test
  - boyut:: S
  - efor:: sonnet-medium
  - sade:: Aynı güvenlik uyarısı haritaya iki kez yazılmasın.
  - kuyruk:: sonra
  - bulundu:: yay-her-12a
- [x] **131** Bekçi: öteki projenin adı depo sahibinin kamu adıyla aynıysa bekçi testi kırılıyor [id:: mot-bas-131] ^mot-bas-131
  - kabul:: proje_adlari kamu_kimligi adlarını dışlar; kamu adlı öteki proje kökü (tam kök adı) yine aranır; test
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/gizlilik.py,tests/test_gizlilik.py
  - sade:: Kişinin herkese açık adı başka bir projenin adına benziyor diye gizli sayılmasın.
  - kuyruk:: sonra
  - bulundu:: yay-her-12a
  - kanit:: test 2423/2423 (11 atlandı; test_bekci önce kırıktı, şimdi geçiyor) · ruff temiz · mypy temiz · dosya: motor/yolharitasi/gizlilik.py, tests/test_gizlilik_is_agaci_70c.py
