---
tur: alan
kategori: "[[Motor]]"
kod: MOT-HRT
---
# Harita (2. parça)

Amaç: Projenin her ayrıntısını tek panelde görmek: nerede kaldık, sırada ne var.

- [x] **4a** Karşılama: SessionStart kancası ilk oturumu fark eder; 3 satır tanıtım + tek sonraki adım (yeni / yarım proje) + harita açılır; kurulu olmayan projede bir kez /yh-kur önerisi (test) [id:: mot-hrt-4a] [dependsOn:: mot-hrt-2d] ^mot-hrt-4a
  - ust:: mot-hrt-4
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: İlk oturumda yh kendini tanıtır ve yapılacak ilk adımı söyler
  - efor:: sonnet-medium
  - kanit:: test 575/575 (tests/test_kanca_karsilama.py 4/4: ilk oturum 3 satır tanıtım + sonraki adım + harita, sonra sessiz; resume karşılamaz; kurulu olmayan projede bir kez /yh-kur; YH_TARAYICI=0 iken açıcı çağrılmaz) · takım koşusunda tarayıcı çağrısı 0 · ruff+mypy temiz · dosya: motor/yolharitasi/kanca.py, harita_sayfa.py, tests/__init__.py
  - bulunan:: 1/1
- [x] **4c** Haritada Buradan başla kutusu: harita boşken ya da ilk günlerde komutlar ve ilk adım (test) [id:: mot-hrt-4c] [dependsOn:: mot-hrt-2a] ^mot-hrt-4c
  - ust:: mot-hrt-4
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Haritada yeni kişiye ne yapacağını söyleyen bir kutu durur
  - efor:: sonnet-medium
  - kanit:: test 577/577 (tests/test_harita_kokpit.py: boş veri ve biten<=3 iken Buradan başla kutusu: ilk adım + /yh, /yh-kur, yh ekle, yh goster; olgun haritada yok; 6 kutu sayısı korunur) · dosya: harita/kokpit.js, harita/harita.html, tests/test_harita_kokpit.py
- [x] **5** Geçiş ve deneme [id:: mot-hrt-5] ^mot-hrt-5
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Eski Obsidian haritası isteğe bağlı kalır, yeni harita kişiyle denenir
  - efor:: sonnet-medium
  - [x] **5a** Obsidian isteğe bağlı: yh-agac ve Harita.canvas varsayılan kurulumdan çıkar, yeni özellik almaz; TASARIM §11 yeniden; K-0067 yerine K-0071 (test: kurulum listesi) [id:: mot-hrt-5a] [dependsOn:: mot-hrt-3] ^mot-hrt-5a
    - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
    - sade:: Obsidian zorunlu olmaktan çıkar, isteyen yine kullanır
    - efor:: sonnet-medium
    - kanit:: Harita.canvas varsayılan üretimden çıktı: yalnız [gorunum] obsidian=true ya da var olan dosyada yazılır (cizim.obsidian_istendi); yh-agac kurulumu yalnız yh kur --eklenti --onay; TASARIM §11.3/11.4, yh-kur, hat.md K-0071 notu; yeni test test_varsayilan_uretimde_canvas_yok_istenirse_var; 584 test OK, ruff temiz, mypy temiz
  - [x] **5b** Uçtan uca: boş örnek projede kurulum, karşılama, harita; madde bitince panel ve yedek yenilenir; dogrula temiz (test) [id:: mot-hrt-5b] [dependsOn:: mot-hrt-3, mot-hrt-4] ^mot-hrt-5b
    - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
    - sade:: Sıfırdan kurulumdan ilk biten işe kadar bütün akış sınanır
    - efor:: sonnet-medium
    - kanit:: test: tests/test_harita_uctan_uca.py 2/2; tam takım 582 test OK; ruff + mypy temiz; gorunum.uret Harita.html'i de yeniler
  - [x] **5c** Görsel deneme: kişi haritadan nerede kaldığımızı, sıradaki işi, kendisinden bekleneni, sorunları ve hataları söyleyebiliyorsa onay [id:: mot-hrt-5c] [dependsOn:: mot-hrt-5b] ^mot-hrt-5c
    - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
    - sade:: Kişi haritaya bakıp her şeyi anlayabiliyorsa iş biter
    - efor:: sonnet-medium
    - soru:: Haritayı aç (yol-haritasi/_durum/Harita.html). Nerede kaldığımızı, sıradaki işi, senden beklenen şeyi, açık sorunları ve hataları buradan söyleyebiliyor musun? Onay mı, hangi kısım eksik?
    - bulunan:: 1/1
    - karar:: K-0089
    - kanit:: kişi: onay (K-0089), Harita.html beş bilgiyi okutuyor
- [x] **1e** Sağlık verisi: yh bitti test / lint / tip sonucunu Tarif'e son başarılı olarak yazar; panoda son yeşil test, sayısı ve zamanı (test) [id:: mot-hrt-1e] ^mot-hrt-1e
  - ust:: mot-hrt-1
  - efor:: sonnet-medium
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Panoda testlerin en son ne zaman ve kaç taneyle geçtiği görünür
  - kanit:: test 533/533 (yeni: tests/test_haritaveri_saglik.py) · ruff, mypy temiz · dosya: motor/yolharitasi/haritaveri.py
- [x] **1f** Kilometre önerisi: kilometre taşı yoksa motor kategori ve fikirlerden 2–3 durak önerir, kişiye bir kez sorulur; bitiş tahmini duraklara göre (test) [id:: mot-hrt-1f] ^mot-hrt-1f
  - ust:: mot-hrt-1
  - efor:: sonnet-medium
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Yolda ara duraklar önerilir, bitiş tahmini bu duraklara göre yapılır
  - kanit:: test 535/535 + 2 yeni (tests/test_haritaveri_oneri.py); ruff ve mypy temiz; dosya: motor/yolharitasi/haritaveri.py _oneri, pano.bitis.kilometre_onerisi
- [x] **3e** Panelden kapı cevabı: kişi kapıları ve sorular panelde onay / ret düğmesiyle cevaplanır, yh cevap yazılır; kanıta panelden, tarih ve kişinin sözü düşer; madde ayrıntısında kim, ne zaman, hangi sözle onayladı (test) [id:: mot-hrt-3e] [dependsOn:: mot-hrt-3a] ^mot-hrt-3e
  - ust:: mot-hrt-3
  - efor:: sonnet-medium
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Onay bekleyen işler haritaya bakarken tek tıkla cevaplanır
  - kanit:: test 569/569 (yeni tests/test_harita_cevap.py 5/5), ruff+mypy temiz; dosya: harita/kokpit.js, harita/harita.html, eklenti/yh-harita/extension.js, haritaveri.py ayrinti onay
- [x] **3f** Son bakışından beri: panelde son açılıştan beri biten iş, açılan sorun, yeni ders şeridi; sürücü durunca VS Code bildirimi: N iş bitti, M iş seni bekliyor (test) [id:: mot-hrt-3f] [dependsOn:: mot-hrt-3a] ^mot-hrt-3f
  - ust:: mot-hrt-3
  - efor:: sonnet-medium
  - kaynak:: [[F-0012 Kendi harita VS Code panelinde kokpit + yol, yeni kişi yönlendirilir]]
  - sade:: Haritayı açınca son bakıştan beri neyin değiştiği ve gece ne bittiği görünür
  - kanit:: test 2/2 tests/test_harita_sonbak.py (fark, şerit html, sürücü durunca bildirim); harita testleri 68/68; ruff temiz; dosya: eklenti/yh-harita/extension.js, harita/kokpit.js, harita/harita.html
