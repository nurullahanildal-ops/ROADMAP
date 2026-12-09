---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-DSK
kilometre: "[[FAZ 6 C diski ve fiziksel düzen]]"
---
# FAZ 6 C diski ve fiziksel düzen (2. parça)

- [x] **7a** Yol etkisi sorgusu [id:: eko-dsk-7a] ^eko-dsk-7a
  - ust:: eko-dsk-7
  - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
  - dosyalar:: motor/yolharitasi/eko/etki.py, tests/test_eko_etki.py
  - efor:: sonnet-medium
  - oncelik:: P3
  - kanit:: test 8/8 tests.test_eko_etki (+ test_eko_tasima 32/32), ruff temiz, mypy temiz; dosya: motor/yolharitasi/eko/etki.py, tests/test_eko_etki.py
- [x] **7b** Karantina [id:: eko-dsk-7b] [dependsOn:: eko-dsk-7a, eko-dsk-1b] ^eko-dsk-7b
  - ust:: eko-dsk-7
  - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
  - dosyalar:: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
  - efor:: sonnet-medium
  - oncelik:: P3
  - kanit:: test 33/33 tests.test_eko_tasima (7 yeni karantina testi; test_altsurec_kodlama'da önceden var olan test_kos_surucu.py:24 hatası), ruff temiz, mypy temiz; dosya: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
- [x] **8** Claude kalıntıları [id:: eko-dsk-8] ^eko-dsk-8
  - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
  - efor:: sonnet-medium
  - [x] **8a** Kalıntı taraması [id:: eko-dsk-8a] ^eko-dsk-8a
    - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
    - dosyalar:: motor/yolharitasi/eko/kalinti.py, tests/test_eko_kalinti.py
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: test 7/7 tests.test_eko_kalinti; ruff temiz; mypy temiz; dosya: motor/yolharitasi/eko/kalinti.py, tests/test_eko_kalinti.py
  - [x] **8b** Tek klasöre toplama [id:: eko-dsk-8b] [dependsOn:: eko-dsk-8a] ^eko-dsk-8b
    - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: ölçüm: 9 aday, 747 KB tarandı (salt okur); dosya: yol-haritasi/rapor/claude-kalinti-toplama.md
    - makine:: ana
- [x] **9** Yeni proje yeri [id:: eko-dsk-9] ^eko-dsk-9
  - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
  - efor:: sonnet-medium
  - [x] **9a** Kök önerisi [id:: eko-dsk-9a] ^eko-dsk-9a
    - kaynak:: [[F-0087 Disk toplama ve silme güvencesi bütün projeler tek düzende]]
    - dosyalar:: motor/yolharitasi/proje.py, tests/test_proje.py
    - efor:: sonnet-medium
    - oncelik:: P3
    - kanit:: test 22/22 tests.test_proje (5 yeni KokOnerTesti); ruff temiz; mypy temiz; dosya: motor/yolharitasi/proje.py, tests/test_proje.py
- [x] **11** Geçiş planı komuta bağlansın (yh proje gec --kuru) [id:: eko-dsk-11] ^eko-dsk-11
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_proje_gecis.py
  - sade:: Eski düzenli projenin geçiş planı tek komutla ekrana basılır, hiçbir şey yazılmaz
  - bulundu:: eko-dsk-5a
  - karar:: K-0750
  - oncelik:: P3
  - kanit:: test 41/41 tests.test_proje_gecis tests.test_proje tests.test_cli_esleme; secili liste 1426 testte 6 hata yalniz tests/test_kur.py (git clone safe.directory ortam hatasi), 6 atlanan; ruff/mypy temiz; dosya: motor/yolharitasi/cli.py, tests/test_proje_gecis.py
