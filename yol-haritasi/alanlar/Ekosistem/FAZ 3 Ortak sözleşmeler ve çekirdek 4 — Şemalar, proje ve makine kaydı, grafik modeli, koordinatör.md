---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-CKR
kilometre: "[[FAZ 3 Ortak sözleşmeler ve çekirdek]]"
---
# FAZ 3 Ortak sözleşmeler ve çekirdek (4. parça)

- [x] **20** Ayarlar sızıntı testi boşa geçiyor [id:: eko-ckr-20] ^eko-ckr-20
  - efor:: sonnet-medium
  - dosyalar:: tests/test_kokpit_sekmeler.py
  - sade:: gizli adresin ekrana çıkmadığını sınayan test aslında hiçbir şeyi sınamıyor
  - bulundu:: eko-ckr-9
  - oncelik:: P3
  - kanit:: test 8/8 tests/test_altsurec_kodlama.py tests/test_kokpit_sekmeler.py · sızıntı taklidinde test düşüyor · ruff/mypy temiz · dosya: tests/test_kokpit_sekmeler.py
- [x] **21** Kuyruk görünümü makine tablosunda dal yazılmamışsa genel kapsamı yok sayıyor [id:: eko-ckr-21] ^eko-ckr-21
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/operasyon.py, tests/test_kapsam_makine.py
  - sade:: dal listesi yazılmamış makine kuyrukta her işi alır gibi görünüyor
  - bulundu:: eko-ckr-9
  - karar:: K-0749
  - oncelik:: P3
  - kanit:: test 59/59 tests/test_kapsam_makine.py tests/test_ajan_cikti.py tests/test_ajan_denetle.py tests/test_altsurec_kodlama.py tests/test_operasyon.py · ruff/mypy temiz · dosya: motor/yolharitasi/operasyon.py, tests/test_kapsam_makine.py
- [x] **22** Sınıflama komutu (yh eko proje sinifla) [id:: eko-ckr-22] ^eko-ckr-22
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/cli.py,tests/test_eko_katalog.py
  - sade:: bir klasörün proje mi modül mü olduğu önerisi komutla görülür
  - bulundu:: eko-ckr-10b
  - karar:: K-0760
  - oncelik:: P3
  - kanit:: test 58/58 tests/test_eko_katalog.py, test_argparse_311, test_cli_esleme · ruff/mypy temiz · geniş liste 1435 test: 6 hata yalnız kurulum testlerinde (git 'dubious ownership', ortam; değişiklikten bağımsız), 6 atlanan · dosya: motor/yolharitasi/cli.py, tests/test_eko_katalog.py
- [x] **23** Sorgu düzeltmesi: Motorun YÜKSEK bulgusu ('K-0100 ile K-0649 aynı konuda farklı cevap') yanlış ala [id:: eko-ckr-23] ^eko-ckr-23
  - kaynak:: K-0763
  - efor:: sonnet-medium
  - alinti:: motor/yolharitasi/sorgu_tara.py:48#711f17d9
  - oncelik:: P3
  - dosyalar:: motor/yolharitasi/sorgu_tara.py,tests/test_sorgu_tara.py
  - kanit:: test 28/28 tests/test_sorgu_tara.py tests/test_sorgu_uygula.py · ruff/mypy temiz · dosya: motor/yolharitasi/sorgu_tara.py · dosya: tests/test_sorgu_tara.py · çelişki süzgeci karar kimliklerini (K-nnnn) de karşılaştırır; K-0100/K-0649 regresyon testi + aynı kimliğe farklı cevap hâlâ çelişki testi; alıntılanan :48 satırına tuzak notu
  - bulunan:: 1/1
