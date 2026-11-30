---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (10. parça)

- [x] **62** Yeni projede hat kur alanı kendisi bulsun ya da açsın [id:: mot-bas-62] ^mot-bas-62
  - kabul:: alan verilmezse: hiç alan yoksa YON-PLN açılır, tek alan varsa o, çoksa liste ile sorulur (test)
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/hat.py, motor/yolharitasi/cli.py, tests/test_hat_varsayilan_alan.py, skills/yh/reference/hat.md, sablonlar/yazilim/sablon.toml, sablonlar/donanim-3b/sablon.toml
  - sade:: Yeni projede plan, kişi alan kodu uydurmadan tek komutla kurulur.
  - bulundu:: mot-bas-1
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_hat_varsayilan_alan 3/3 (boş projede YON-PLN açılır + hat kurulur, tek alan o, çok alan liste ile sorulur); elle: boş projede yh init → yh hat kur 15 aşama; dosya: motor/yolharitasi/hat.py
- [ ] **63** Sorgu düzeltmesi: K-0020 ve K-0031 haritanın belli bir proje adı taşımadan örnek kalmasını istiyor [id:: mot-bas-63] ^mot-bas-63
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
