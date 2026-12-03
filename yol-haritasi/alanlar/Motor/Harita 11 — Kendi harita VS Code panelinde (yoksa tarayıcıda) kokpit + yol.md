---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (11. parça)

- [x] **43** Commit düğmesi ve koşu sonu satırları aynı gruplamayı kullanır; gizli denetim yalnız yeni satıra bakar, test [id:: mot-hrt-43] ^mot-hrt-43
  - kabul:: Panel commit düğmesinden sonra koşu sonu satırları gerçek kalanı gösterir: bir dosya tek işe sayılır (gonder.oner ile aynı), harita kasası bir işe yazılmaz, kişisel bilgi yüzünden atlanan dosya ayrı satırda nedeniyle görünür; izlenen dosyada içerik denetimi yalnız HEAD'e göre eklenen satırlara bakar (eski commit'li satır yeni değişikliği engellemez), izlenmeyen dosya tamamen taranır; unittest, ruff, mypy temiz
  - efor:: sonnet-medium
  - oncelik:: P0
  - dosyalar:: motor/yolharitasi/gonder.py, motor/yolharitasi/kos.py, tests/test_gonder.py, tests/test_kos_sonu_ozeti.py
  - sade:: Commit düğmesi ve koşu sonu aynı şeyi gösterir; eski satırlar yeni değişikliği engellemez.
  - kanit:: test 1700/1700 OK; ruff + mypy temiz; tests/test_gonder.py eklenen satır testi, tests/test_kos_sonu_ozeti.py tek sahip + gizli satır testi; gerçek depoda docs/TASARIM.md ve olaylar.jsonl artık engellenmiyor, Harita.html ev yolu nedeniyle ayrı satırda
- [x] **44** Ekran testi: 1280x800'de metro ilk ekrana sığmıyor (kartlar 340 px) [id:: mot-hrt-44] ^mot-hrt-44
  - kabul:: tests.test_harita_ekran 1280x800 ve 1600x1000'de geçer; metro ilk ekranda, taşan kart 0
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/harita_sayfa.py, tests/test_harita_ekran.py
  - sade:: Küçük ekranda harita sayfasının alt şeridi ilk görünüşte görünmüyor; test bu yüzden kırık.
  - bulundu:: mot-kos-67a
  - oncelik:: P3
  - kanit:: test 4/4 (tests.test_harita_ekran; 1280x800 ve 1600x1000 metroUst < pencereY, taşan 0); iz: commit 16e16063
- [x] **45** Testler gerçek tarayıcıda x.html açıyor: koruma mock'lanmış webbrowser.open'ı tanımıyor; açıcı ve test katmanı kökten kapatılır [id:: mot-hrt-45] ^mot-hrt-45
  - kabul:: tam test koşusunda gerçek açıcı (webbrowser.get) hiç çağrılmaz; varsayılan açıcı mock altında da tanınır; regresyon testi gerçek yolu yakalar
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/harita_sayfa.py, tests/__init__.py
  - sade:: Testler çalışırken tarayıcıda boş sayfa açılmaz.
  - bulundu:: mot-kos-78
  - kanit:: test 2070/2070 (tam takım); ruff temiz; mypy temiz; tests.test_harita_sayfa: mock altında gerçek açıcı (webbrowser.get) çağrılmaz; eski kod mock altında gerçek açıcıya ulaşıyordu (mutasyon denemesi); dosya: motor/yolharitasi/harita_sayfa.py, tests/__init__.py
  - bulunan:: 1/1
- [x] **46** Ekran testi yine kırık: tam takım koşusunda kartlar ve metro ilk ekrana sığmıyor (MOT-HRT-44 sonrası), test [id:: mot-hrt-46] ^mot-hrt-46
  - kabul:: tests.test_harita_ekran tam takım içinde ve tek başına yeşil
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: harita/, tests/test_harita_ekran.py, tests/test_harita_metro_panel.py, tests/test_harita_yerlesim.py
  - sade:: Harita ilk açılışta yine taşıyor; ekran testi kırmızı.
  - bulundu:: mot-kos-92
  - oncelik:: P0
  - soru:: Haritada yol haritası paneli ilk ekrana sığmıyor: yeni pano düzeninde Koşu sonu + İlerleme satırı (340 px) yol haritasının önünde. Ne yapalım?
  - secenek:: Yol haritası + Ayrıntı ilk kart satırının hemen altına gelsin; Koşu sonu + İlerleme altına insin (sıra testi test_harita_yerlesim de güncellenir)
  - secenek:: Düzen kalsın; ekran testi yalnız kartların ilk satırda olmasını denetlesin, metro şartı kalksın
  - secenek:: Kartlar 340 px yerine daha alçak olsun (ör. 260 px), sıra aynı kalsın
  - oneri:: Yol haritası + Ayrıntı ilk kart satırının hemen altına gelsin; Koşu sonu + İlerleme altına insin (sıra testi test_harita_yerlesim de güncellenir)
  - karar:: K-0247
  - kanit:: test 256/256 harita+eklenti testleri (test_harita_ekran tek başına 3 kez OK); dosya: harita/kokpit.js — K-0247: yol+ayrıntı ilk kart satırının altında, koşu sonu+ilerleme altta; test_harita_yerlesim sırası ve test_harita_metro_panel sürükleme kaynağı güncellendi; ruff temiz
