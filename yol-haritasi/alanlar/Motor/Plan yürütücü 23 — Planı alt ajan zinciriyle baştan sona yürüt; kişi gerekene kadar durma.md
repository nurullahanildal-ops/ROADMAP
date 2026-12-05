---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (23. parça)

- [!] **122** Uzak tam takım ölçümü: aynı HEAD'de yerel ve laptop süresi [id:: mot-kos-122] [dependsOn:: mot-kos-119] ^mot-kos-122
  - kabul:: MOT-KOS-119 commit'lendikten sonra: makineler.toml'da laptop için python = "py -3.14"; aynı HEAD'de yerel tam takım süresi ile [kos] tam_takim_makine = "laptop" açıkken laptop süresi (kos_tam_takim olayı) yazılır; laptopta ortam kaynaklı düşen test varsa not edilir; uzak daha yavaşsa ayar kapalı kalır. Ağ (ssh, uzak dal) gerekir; origin'e push yok.
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: .yolharitasi.toml
  - sade:: Testlerin laptopta mı ana makinede mi hızlı koştuğu ölçülüp ayar ona göre seçilsin
  - kuyruk:: sonra
  - bulundu:: mot-kos-119
  - sorun:: S-0088
- [x] **119a** Uzak makinenin Python komutu ayarı ana dala alınsın [id:: mot-kos-119a] ^mot-kos-119a
  - ust:: mot-kos-119
  - kabul:: Hazır kod e13b795b'den (dal yh/is/MOT-KOS-119; yalnız git show / diff ile okunur) alınır: makineler.toml 'python' alanı, öntanım 'py -3', çift tırnak / satır sonu reddedilir; önce kırmızı test; tests/test_tam_takim_uzak.py yalnız bu ayarın testleriyle başlar ve geçer; ruff ve mypy temiz; push yok.
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/makine.py,tests/test_tam_takim_uzak.py
  - sade:: İkinci bilgisayarda hangi Python'un çalıştırılacağı ayardan seçilebilsin.
  - kanit:: test 14/14 tests/test_tam_takim_uzak.py (dosya 119a+119b testlerini birlikte taşır) · dosya: motor/yolharitasi/makine.py · ruff/mypy temiz
- [x] **119b** Tam takım uzakta koşsun, olmazsa yerelde: kod ana dala alınsın [id:: mot-kos-119b] [dependsOn:: mot-kos-119a] ^mot-kos-119b
  - ust:: mot-kos-119
  - kabul:: Hazır kod e13b795b'den (yalnız git show / diff ile okunur) kos.py'ye uygulanır: [kos] tam_takim_makine açıksa commit'li HEAD tam takımı uzakta koşar, sonuç / düşen testler / süre kos_tam_takim olayına aynı biçimde yazılır; makine kapalı, ulaşılamaz ya da yük eşiği aşılmışsa yerelde koşar ve neden olaya yazılır; sahte uzak çalıştırıcılı testler önce kırmızı sonra yeşil; ruff ve mypy temiz; ağ ve push yok.
  - boyut:: M
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_tam_takim_uzak.py
  - sade:: Uzun test turu ikinci bilgisayarda koşar; o kapalıysa eskisi gibi burada koşar.
  - kanit:: test 14/14 tests/test_tam_takim_uzak.py · ölçüm: etkilenen 1109 test OK (9 atlanan) · dosya: motor/yolharitasi/kos.py · ruff/mypy temiz
- [ ] **119c** Gerçek laptopta tek uzak tam takım denemesi (ana oturum, ssh) [id:: mot-kos-119c] [dependsOn:: mot-kos-119b] ^mot-kos-119c
  - ust:: mot-kos-119
  - kabul:: Ana oturumda koşulur (ssh gerekir, ağsız işçiye verilmez; izin K-0312: laptopa deneme dalı gönderilir, origin'e push yok): python = 'py -3.14' ile bir gerçek uzak tam takım biter ve kos_tam_takim olayında sonuç, düşen testler, süre görülür; çıkan hata testle düzeltilir; süre karşılaştırması ve ayarın açık / kapalı kararı MOT-KOS-122'de.
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py,tests/test_tam_takim_uzak.py
  - sade:: Gerçek ikinci bilgisayarda bir kez denenip uzak testin çalıştığı görülsün.
  - oncelik:: P3
- [ ] **123** Uzak yuva testleri tam takım yükünde kararsız: 3 test düşüyor, tek başına 13/13 [id:: mot-kos-123] ^mot-kos-123
  - efor:: sonnet-medium
  - dosyalar:: tests/test_uzak_yuva_3b.py,tests/test_uzak_uctan_uca.py
  - sade:: Üç test yalnız toplu koşuda başarısız oluyor; sağlamlaştırılmalı
  - bulundu:: mot-kos-119
  - oncelik:: P3
