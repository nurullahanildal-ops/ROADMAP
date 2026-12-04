---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (19. parça)

- [ ] **104e** Sınır ve kota: oturum süresi ve paralel tavanı ortak; ayrı hesapta limit o hesaptan; tavan nedeni ve şerit kota notunu yazar, test [id:: mot-kos-104e] [dependsOn:: mot-kos-104d] ^mot-kos-104e
  - ust:: mot-kos-104
  - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
  - sade:: Uzak makine aynı hesapta kotayı artırmaz; ekran bunu açıkça söyler.
  - dosyalar:: motor/yolharitasi/yuva.py, motor/yolharitasi/serit.py, tests/test_uzak_yuva_3e.py
  - efor:: sonnet-medium
  - oncelik:: P3
- [ ] **105** Görünüm, disk, belge, sınama [id:: mot-kos-105] [dependsOn:: mot-kos-104] ^mot-kos-105
  - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
  - efor:: sonnet-low
  - [ ] **105a** `yh ikinci KOD --makine <ad>`, şerit simülasyonu uzak yuvaları gösterir, kokpit "Ajan başlat" makine seçimi, test [id:: mot-kos-105a] ^mot-kos-105a
    - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
    - sade:: Kişi işi hangi makinede başlatacağını seçer ve görür.
    - dosyalar:: motor/yolharitasi/ikinci.py, motor/yolharitasi/serit.py, motor/yolharitasi/harita_sayfa.py, tests/test_uzak_gorunum_4a.py
    - efor:: sonnet-medium
    - oncelik:: P2
  - [ ] **105b** Disk: iş ağaçları ve çıktılar isteğe bağlı uzak çıktı klasörüne, test [id:: mot-kos-105b] [dependsOn:: mot-kos-105a] ^mot-kos-105b
    - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
    - sade:: Ana makinenin dolan diski rahatlar.
    - dosyalar:: motor/yolharitasi/is_agaci.py, motor/yolharitasi/uzak.py, tests/test_uzak_disk_4b.py
    - efor:: sonnet-medium
    - oncelik:: P2
  - [ ] **105c** Belge: tasarım belgesinde yeni bölüm, koşu başvurusu, README iki dil; Windows SSH tuzakları; ortak bilgi kararı [id:: mot-kos-105c] [dependsOn:: mot-kos-105b] ^mot-kos-105c
    - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
    - sade:: Uzak makinenin kuruluşu ve kuralları tek yerde yazılı.
    - dosyalar:: docs/TASARIM.md, skills/yh/reference/kos.md, README.md, README.en.md
    - efor:: sonnet-low
    - oncelik:: P2
  - [ ] **105d** Uçtan uca (sahte ssh, yerel süreç): 1 yerel + 1 uzak yuva aynı anda; aynı dosyalı iki iş birlikte başlamaz; `_durum/` yalnız yerelde; özellik kapalıyken tam takım aynı; gizlilik testi geçer [id:: mot-kos-105d] [dependsOn:: mot-kos-105c] ^mot-kos-105d
    - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
    - sade:: İki makineli koşu insansız sınanır.
    - dosyalar:: tests/test_uzak_uctan_uca.py
    - efor:: sonnet-medium
    - oncelik:: P3
  - [ ] **105e** Gerçek iki makinede deneme: `makine denetle` + `uzak` ile test + bir uzak yuva işi; kanıt kişi onayı [id:: mot-kos-105e] [dependsOn:: mot-kos-105d] ^mot-kos-105e
    - kaynak:: [[F-0060 Uzak makine desteği komutları ve iş yuvalarını SSH ile ikinci makineye]]
    - sade:: Özellik gerçek ikinci makinede bir kez denenir.
    - dosyalar:: yol-haritasi/rapor/uzak-makine-deneme.md
    - efor:: sonnet-medium
    - oncelik:: P3
