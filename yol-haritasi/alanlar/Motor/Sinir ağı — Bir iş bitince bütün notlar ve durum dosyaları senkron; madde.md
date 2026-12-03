---
tur: alan
kategori: "[[Motor]]"
kod: MOT-AG
---
# Sinir ağı

Amaç: Bir iş bitince bütün notlar ve durum dosyaları senkron; madde, sorun, karar, ders, fikir notları çift yönlü bağlı (F-0010)

- [x] **1** Sinir ağı: bir iş bitince bütün notlar ve durum dosyaları senkron, notlar çift yönlü bağlı (F-0010) [id:: mot-ag-1] ^mot-ag-1
  - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
  - oncelik:: P1
  - [x] **1a** Yayılım: ag.py bağ tablosu (olay → tüketici), ag.yay her yazma komutundan sonra; DEGISTIREN ve yerimi çağrıları tabloya; tüketici hatası uyarı (test) [id:: mot-ag-1a] ^mot-ag-1a
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: test: tests/test_ag.py 5 test OK, tüm süit 337 OK; ruff + mypy temiz
    - sade:: Bir yazma işi bitince ilgili bütün not ve durum dosyaları otomatik güncellenir.
  - [x] **1b** Wikilink alanlar: sorun / karar / bulundu / kaynak değerleri [[…]]; ayrıştırıcı iki biçimi okur; yh yeniden bagla dönüştürür (test) [id:: mot-ag-1b] ^mot-ag-1b
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: test 341/341
    - sade:: Notlar arası bağlar tıklanabilir bağlantı olarak yazılır, eski biçim de okunur.
  - [x] **1c** Geri bağ bloğu: sorun, karar, ders, fikir notlarında yh:baglar bloğu, iki yönlü; gövdeye dokunmaz (test) [id:: mot-ag-1c] ^mot-ag-1c
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: test 345/345; ruff, mypy temiz; tests/test_geribag.py 4 test
    - sade:: Sorun, karar, ders ve fikir notlarının sonunda karşılıklı bağ listesi tutulur.
  - [x] **1d** Kapanış zinciri: bitti → sorun, üst, fikir ilerlemesi, kilometre, karar uygulandı, bulundu kaynağı; aynı soru tek cevapla kapanır (test) [id:: mot-ag-1d] ^mot-ag-1d
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: test 351/351 (6 yeni: tests/test_kapanis.py); ruff, mypy temiz; kapanis.py zinciri + suzgec.cevap aynı soru
    - sade:: Bir iş bitince bağlı sorun, üst iş, fikir, kilometre ve karar birlikte güncellenir.
  - [x] **1e** Bayat durum: kos durum son çıkışı, devir, SIMDI kaynağın güncel hâline bakar (test) [id:: mot-ag-1e] ^mot-ag-1e
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: test 355/355 · ruff temiz · mypy temiz · tests/test_bayat.py 4 test: kos son_cikis kapanan madde / plan bitti bayatsa düşer (kos.py _cikis_bayat), devir kartı ve SIMDI bitti sonrası güncel
    - sade:: Durum özetleri eskimez, her zaman kaynağın güncel hâline bakar.
  - [x] **1f** Denetim: dogrula kopuk / tek yönlü / yetim bağ; yh ag durum ≤ 1 KB (test) [id:: mot-ag-1f] ^mot-ag-1f
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: geribag.denetle (kopuk/tek yönlü/yetim) + dogrula entegre + yh ag durum 50 B; 361 test OK, ruff+mypy temiz
    - sade:: Kopuk, tek yönlü ve sahipsiz bağlar denetlenir, kısa bir özet verilir.
  - [x] **1g** Uçtan uca: örnek kasada zincir, türetilmiş dosyalar güncel, dogrula temiz; bu kasada bagla kuru koşusu kişiye (test_uctan_uca) [id:: mot-ag-1g] ^mot-ag-1g
    - kaynak:: [[F-0010 Sinir ağı komutlar arası senkron ve notlar arası çift yönlü bağ]]
    - oncelik:: P1
    - kanit:: tests/test_ag_uctan_uca.py 2/2; tam takım 366 OK; ruff temiz; mypy temiz (48 dosya). Bu kasada bagla kuru koşusu: çevrilecek 0, zaten wikilink 75, çözülmedi 0 (75 dönüşüm 13:18 yeniden_bagla ile çalışma ağacında, commit'lenmemiş); dogrula hata 0 uyarı 23; yh ag durum temiz
    - sade:: Örnek projede zincirin baştan sona çalıştığı ve denetimin temiz çıktığı denenir.
- [x] **2** Kilometre kapısı: bitti tanımı sınanmadan kilometre bitmez [id:: mot-ag-2] ^mot-ag-2
  - kaynak:: [[F-0043 Kilometre kapısı bitti tanımı sınanmadan kilometre bitmez]]
  - efor:: sonnet-medium
  - [x] **2a** Sınama komutlu kilometre son maddede doğrulamaya geçer; kapı geç, koşullu ya da kal der, test [id:: mot-ag-2a] ^mot-ag-2a
    - kaynak:: [[F-0043 Kilometre kapısı bitti tanımı sınanmadan kilometre bitmez]]
    - efor:: opus-high
    - sade:: Ara hedefin sınama komutu varsa son iş bitince çalışır; sonuç geçti, şartlı ya da kaldı.
    - oncelik:: P3
    - kanit:: test 199/199 + 3 atlandı (24 dosya tek koşu: tests.test_kmkapi_2a 10/10 + kapanış, ağ, kilometre_ac ve belge testleri); ruff temiz; mypy temiz (137 dosya). dosya: motor/yolharitasi/kmkapi.py
  - [x] **2b** Komutsuz kilometre eskisi gibi kapanır, devirde sınanmadı uyarısı, test [id:: mot-ag-2b] ^mot-ag-2b
    - kaynak:: [[F-0043 Kilometre kapısı bitti tanımı sınanmadan kilometre bitmez]]
    - efor:: sonnet-medium
    - sade:: Sınama komutu olmayan ara hedef bugünkü gibi kapanır, kartta yalnız uyarı çıkar.
    - oncelik:: P3
    - kanit:: test 172/172 (21 dosya: tests/test_kmkapi_2b.py 4/4 + kmkapi_2a, devir, kapanış, bitiş testleri); ruff temiz; mypy temiz (137 dosya). dosya: motor/yolharitasi/devir.py, motor/yolharitasi/kmkapi.py, tests/test_kmkapi_2b.py
  - [x] **2c** Koşullu sonuç kişiye tek soru; bayraklı kapanışta bütünsel sınama önerisi, test [id:: mot-ag-2c] ^mot-ag-2c
    - kaynak:: [[F-0043 Kilometre kapısı bitti tanımı sınanmadan kilometre bitmez]]
    - efor:: sonnet-medium
    - sade:: Şartlı geçişte kişiye tek soru gider; önemli bulgu varsa hedef baştan denenir.
    - oncelik:: P3
    - kanit:: test 6/6 tests/test_kmkapi_2c (+2a/2b 14, test_kos OK); dosya: motor/yolharitasi/kmkapi.py; koşullu sonuçta tek kişi sorusu, kabul sonraki sınamada bitti; bulgu bayrağı sınanmış kilometreyi yeniden dogrulama'ya alır; ruff, mypy temiz
