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
- [x] **63** Sorgu düzeltmesi: K-0020 ve K-0031 haritanın belli bir proje adı taşımadan örnek kalmasını istiyor [id:: mot-bas-63] ^mot-bas-63
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
  - kanit:: kişi: K-0173 · test tests/test_bekci.py 4/4 (test_obur_proje_adi_yok depo dışı listeyle); git grep -i ikinci proje adı 0 eşleşme; dosya: motor/yolharitasi/gizlilik.py
- [x] **64** Sorgu düzeltmesi: K-0102 'yarım hattı tek komutla süren akış yok' bayat: yh yarim --hepsi var (MOT [id:: mot-bas-64] ^mot-bas-64
  - efor:: sonnet-medium
  - bulundu:: mot-bas-46
  - kanit:: dosya: yol-haritasi/kararlar/K-0102 Yarım proje koşusunu baştan sona tek komutla başlatan akış yok.md · ölçüm sorgula tara A-J 0 bulgu, K-0102 anılmıyor
- [x] **65** Sorgu düzeltmesi: MOT-BAS-2i 'gerçek ikinci projede baştan sona dener' diyor, kanıt sahte STATE ku [id:: mot-bas-65] ^mot-bas-65
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
  - kanit:: kişi: K-0163 · dosya: yol-haritasi/alanlar/Motor/Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak.md (2i başlığı daraltılmış, 'gerçek ikinci projede baştan sona' ifadesi 0 geçiyor) · ölçüm sorgula tara A-J 0 bulgu; MOT-BAS-23/45/54 ile aynı düzeltme, gerçek proje denemesi YAY-HER-12
- [x] **66** Yarım hat: ad ortasında STATE / günlük / devam geçen defterler tanınmıyor [id:: mot-bas-66] ^mot-bas-66
  - kabul:: WORK_STATE.md, v2_gunluk.md, V2_DEVAM.md defter sayılır; test
  - efor:: sonnet-low
  - dosyalar:: motor/yolharitasi/bak.py
  - sade:: Kişinin kaldığı yeri yazdığı dosya adı başka sözle başlıyorsa yh onu görmüyor.
  - bulundu:: yay-her-12
  - kanit:: test: tests.test_bak 4/4 OK (yeni test_ad_ortasinda_defter_sozcugu); ruff temiz; dosya: motor/yolharitasi/bak.py, tests/test_bak.py
- [x] **67** yh yarim --hepsi kurulmamış projede tek satır hatayla duruyor [id:: mot-bas-67] ^mot-bas-67
  - kabul:: kurulmamış kökte --hepsi keşfi yapar ve init komutunu söyler ya da kişiye sorar; test
  - efor:: sonnet-medium
  - sade:: Yeni projede tek komut ilk adımda kalıyor, ne yapılacağını söylemiyor.
  - bulundu:: yay-her-12
  - kanit:: test: tests.test_yarim_hepsi + test_cli_esleme 18/18 OK (yeni KurulmamisKokTesti); ruff temiz; dosya: motor/yolharitasi/cli.py, tests/test_yarim_hepsi.py
- [ ] **68** Sorgu paketi yük taşıyan seçim olarak yh'nin kendi hat maddelerini veriyor, projenin kararlarını değil [id:: mot-bas-68] ^mot-bas-68
  - kabul:: yarım hatta paket hat:: yarim maddelerini almaz; projede bulunan ADR / karar belgeleri girer; test
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_tara.py
  - sade:: Denetçiye projenin kendi kararları yerine yh'nin iş adımları gösteriliyor.
  - bulundu:: yay-her-12
- [ ] **69** Onay turu: durma satırı 13 konu, soru 12 konu diyor [id:: mot-bas-69] ^mot-bas-69
  - kabul:: birleşen konu iki yerde aynı sayılır; test
  - efor:: sonnet-medium
  - sade:: Kişiye bekleyen soru sayısı iki yerde farklı görünüyor.
  - bulundu:: yay-her-12
- [ ] **70** Ajan sorgu bulgusu motor bulgusuyla aynıysa onay turunda iki ayrı konu oluyor [id:: mot-bas-70] ^mot-bas-70
  - kabul:: aynı dosya:satır ve aynı konu tek soru olur; test
  - efor:: sonnet-medium
  - sade:: Aynı sorun kişiye iki kez soruluyor.
  - bulundu:: yay-her-12
