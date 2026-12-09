---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-CKR
kilometre: "[[FAZ 3 Ortak sözleşmeler ve çekirdek]]"
---
# FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça)

Amaç: harita kökü kod kökünden ayrılır, yh-kur projeye tam yh yerine kayıt yapar · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [x] **6d** Uçtan uca [id:: eko-ckr-6d] [dependsOn:: eko-ckr-6c] ^eko-ckr-6d
  - ust:: eko-ckr-6
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - dosyalar:: tests/test_uzak_harita.py
  - efor:: sonnet-medium
  - oncelik:: P3
  - kanit:: test: tests.test_uzak_harita 2/2 OK (+ test_kod_kok_6b, test_iki_depo_commit_6c); ruff temiz; dosya: tests/test_uzak_harita.py
- [x] **7a** `yh proje kaydol <yol>` [id:: eko-ckr-7a] ^eko-ckr-7a
  - ust:: eko-ckr-7
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - dosyalar:: motor/yolharitasi/proje.py, motor/yolharitasi/cli.py, tests/test_proje.py
  - efor:: sonnet-medium
  - oncelik:: P2
  - kanit:: test 41/41 (test_proje, test_eko_katalog), ruff temiz, mypy temiz; dosya: motor/yolharitasi/proje.py, motor/yolharitasi/cli.py, tests/test_proje.py
- [ ] **7b** yh-kur skill'i kaydola döner [id:: eko-ckr-7b] [dependsOn:: eko-ckr-7a] ^eko-ckr-7b
  - ust:: eko-ckr-7
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - dosyalar:: skills/yh-kur/SKILL.md, tests/test_eklenti.py, tests/test_kur.py
  - efor:: sonnet-medium
  - oncelik:: P3
- [ ] **7c** Eski düzen uyarısı [id:: eko-ckr-7c] [dependsOn:: eko-ckr-7a] ^eko-ckr-7c
  - ust:: eko-ckr-7
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - sade:: projede tam harita varsa kaydol durur ve geçişi (FAZ 6 kartı) söyler; eski proje bozulmaz
  - dosyalar:: motor/yolharitasi/proje.py, tests/test_proje.py
  - efor:: sonnet-medium
  - oncelik:: P3
- [x] **1b-1** Proje kaydını okuma [id:: eko-ckr-1b-1] ^eko-ckr-1b-1
  - ust:: eko-ckr-1b
  - kabul:: katalog.projeler eko/*.toml içindeki geçerli proje kayıtlarını döndürür; bozuk dosya ya da kayıt istisna atmadan hataya düşer, klasör yoksa boş; metin() özet verir; test_eko_katalog okuma testleri geçer, ruff+mypy temiz
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/katalog.py,tests/test_eko_katalog.py
  - sade:: Kayıtlı projeler listesi okunur; bozuk bir dosya bütün listeyi bozmaz, yalnız uyarı olur
  - karar:: K-0600
  - oncelik:: P2
  - kanit:: test 19/19 tests.test_eko_katalog; ruff+mypy temiz; dosya: motor/yolharitasi/eko/katalog.py
- [x] **1b-2** Proje kaydı yazma [id:: eko-ckr-1b-2] [dependsOn:: eko-ckr-1b-1] ^eko-ckr-1b-2
  - ust:: eko-ckr-1b
  - kabul:: katalog.proje_ekle doğrulanmış kaydı eko/projeler.toml'a LF ile ekler; geçersiz kayıt ve aynı ad (büyük/küçük harf duyarsız) YhHata verir; tırnak, ters bölü ve satır sonu içeren değer geri okununca aynı çıkar (TOML kaçışı); testler geçer, ruff+mypy temiz
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/katalog.py,tests/test_eko_katalog.py
  - sade:: Yeni proje deftere güvenle eklenir; aynı ad iki kez yazılmaz, bozuk kayıt reddedilir
  - karar:: K-0610
  - oncelik:: P2
  - kanit:: test 33/33 (test_eko_katalog, test_eko_windows), ruff temiz, mypy temiz, dosya: motor/yolharitasi/eko/katalog.py, dosya: tests/test_eko_katalog.py
- [ ] **1b-3** Proje kaydı komutu (yh eko proje) [id:: eko-ckr-1b-3] [dependsOn:: eko-ckr-1b-2] ^eko-ckr-1b-3
  - ust:: eko-ckr-1b
  - kabul:: yh eko proje kayıtları listeler, ad verilirse --aciklama/--tur ile kaydeder; --json {projeler, hatalar} verir; hata varsa çıkış 1; komut düzeyi test (geçici harita) geçer, ruff+mypy temiz
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_eko_katalog.py
  - sade:: Kişi tek komutla projeleri görür ya da yeni proje kaydeder
  - karar:: K-0620
  - oncelik:: P2
- [ ] **9** Sorgu düzeltmesi: Ayarlar görünümündeki 'Koşunun aldığı dallar' satırı yalnız global `[kos] yalniz [id:: eko-ckr-9] ^eko-ckr-9
  - kaynak:: K-0647
  - efor:: sonnet-medium
  - alinti:: motor/yolharitasi/haritaveri.py:918#e83f09bf
