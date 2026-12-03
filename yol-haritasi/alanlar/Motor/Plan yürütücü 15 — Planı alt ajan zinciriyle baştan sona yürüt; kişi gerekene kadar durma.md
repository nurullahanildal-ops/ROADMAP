---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (15. parça)

- [!] **86** Paralel güvence testi tam testte kararsız: hazırlık tutmazsa ikinci iş 'başka oturumda sürüyor' ile kalıyor [id:: mot-kos-86] ^mot-kos-86
  - efor:: sonnet-medium
  - dosyalar:: tests/test_paralel_guvence_78.py
  - sade:: Bir test tek başına geçiyor, bütün testlerle birlikte bazen kalıyor; yarışı bulup sabitle.
  - bulundu:: mot-bas-118
  - kanit:: dosya: motor/yolharitasi/esdongu.py (_bosalt: 5 kutu sıfırlama olay.Kilit altında); yük altında test_paralel_guvence_78 test 8/8 (önce 1/8); ruff temiz, mypy temiz; tam testte ilgisiz test_harita_ekran metro 1600x1000 hatası ayrı
  - bulunan:: 0/1
  - sorun:: S-0056
- [ ] **87** Eşzamanlı döngü: sürücünün [ ] geri alışı kilitsiz, işçinin bitti yazımıyla yarışıp kayboluyor [id:: mot-kos-87] ^mot-kos-87
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/esdongu.py
  - sade:: Bekleyen işin geri bırakılışı, aynı anda biten işin kaydıyla çakışıp siliniyor.
  - bulundu:: mot-kos-86
  - oncelik:: P3
- [ ] **89** Hız testi yükte kararsız: ilk dolum bitmeden hız iniyor, üçüncü yuva açılmıyor [id:: mot-kos-89] ^mot-kos-89
  - efor:: sonnet-medium
  - oncelik:: P3
  - dosyalar:: tests/test_hiz_75b.py
  - sade:: Bir hız testi makine yoğunken yanlışlıkla kalıyor; test ilk üç işin başlamasını beklemeli.
  - bulundu:: mot-kos-81
- [ ] **90** Sorgu düzeltmesi: Plan kendini besliyor: 7 günde 793 madde eklendi, 790 kapandı; net sıfır, yüzde [id:: mot-kos-90] ^mot-kos-90
  - efor:: sonnet-medium
  - bulundu:: mot-kos-81
  - alinti:: motor/yolharitasi/onemsira.py:3#e2da5ffb
  - oncelik:: P3
- [ ] **91** Sorgu düzeltmesi: İşçiye verilen dosya ipucu tutmuyor: 133 ölçümde önerilen dosya medyanı 0, ortak [id:: mot-kos-91] ^mot-kos-91
  - kaynak:: K-0234
  - efor:: sonnet-medium
  - alinti:: .claude/agents/yh-isci.md:16#11bcd314
  - oncelik:: P3
- [ ] **92** Test süresi: işçi yalnız etkilenen test modüllerini koşar; tam takım sürücüde toplu / paralel; uykulu yük testleri gece [id:: mot-kos-92] ^mot-kos-92
  - kabul:: İşçi paketinde tam takım yerine değişen dosyaya bağlı test listesi; tam takım N işte bir sürücüde; ölçüm: iş başına süre medyanı 929 sn'den belirgin düşer (kos olcum); tam takım 2188 test 853 sn ölçümü yeniden alınır
  - boyut:: M
  - efor:: opus-high
  - oncelik:: P0
  - dosyalar:: .claude/agents/yh-isci.md, motor/yolharitasi/kos.py, motor/yolharitasi/kanit.py, skills/yh/reference/kos.md
  - kaynak:: K-0236
  - sade:: Her iş 14 dakikalık tüm testi koşuyordu; artık yalnız ilgili testler, tümü arada bir.
