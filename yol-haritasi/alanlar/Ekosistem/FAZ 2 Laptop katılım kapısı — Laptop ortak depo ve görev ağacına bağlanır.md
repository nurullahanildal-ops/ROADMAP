---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KTL
kilometre: "[[FAZ 2 Laptop katılım kapısı]]"
---
# FAZ 2 Laptop katılım kapısı

Amaç: Laptop ortak depo ve görev ağacına bağlanır; kapı geçmeden paralel geliştirme başlamaz

- [x] **1** Laptop hazırlığı [id:: eko-ktl-1] ^eko-ktl-1
  - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
  - efor:: sonnet-medium
  - [x] **1a** Salt okunur denetim [id:: eko-ktl-1a] ^eko-ktl-1a
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
    - kanit:: ölçüm: yh makine denetle laptop 7 hazır, 1 eksik (claude 2.1.191 < 2.1.336), 2026-12-07
  - [x] **1b** Devir kartı üret [id:: eko-ktl-1b] [dependsOn:: eko-ktl-1a] ^eko-ktl-1b
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: yol-haritasi/rapor/, README.md
    - efor:: sonnet-medium
    - oncelik:: P1
    - kanit:: kart yol-haritasi/rapor/laptop-katilim-karti.md (gerçek değerler, ilk satır BASLIK, <…> yer tutucu yok) + README bağlantısı · 183 test OK (3 atlandı), ruff temiz · AÇIK ön koşul: varez/yol-haritasi Gitea'da yok (EKO-KTL-5), kartta yazılı; kart laptopta uygulanmadı
    - bulunan:: 0/1
- [ ] **2** Laptop katılımı [id:: eko-ktl-2] [dependsOn:: eko-ktl-1] ^eko-ktl-2
  - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
  - efor:: sonnet-medium
  - [?] **2a** Kurulum ve klon [id:: eko-ktl-2a] ^eko-ktl-2a
    - kabul:: Yeni makinede ROADMAP klonu C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP\ altına; var olan klon taşınmaz (FAZ 6, K-0342)
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - soru:: EKO-KTL-2a laptopta elle/uzaktan yapılacak ve ortak depo (EKO-KTL-5) henüz Gitea'da yok. Laptop adımları nasıl uygulansın?
    - secenek:: Depo açılınca kartı laptopta ben uygularım
    - secenek:: Depo açılınca ana oturum SSH ile uygulasın
    - oneri:: Depo açılınca kartı laptopta ben uygularım
  - [ ] **2b** İlk bağımsız görev [id:: eko-ktl-2b] [dependsOn:: eko-ktl-2a] ^eko-ktl-2b
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **3** Kesin kabul kapısı [id:: eko-ktl-3] [dependsOn:: eko-ktl-2] ^eko-ktl-3
  - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
  - efor:: sonnet-medium
  - [ ] **3a** İki yönlü Git [id:: eko-ktl-3a] ^eko-ktl-3a
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: motor/yolharitasi/eko/kapi.py, tests/test_eko_kapi.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3b** Sahiplik yarışı ve merge [id:: eko-ktl-3b] [dependsOn:: eko-ktl-3a] ^eko-ktl-3b
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: motor/yolharitasi/eko/kapi.py, tests/test_eko_kapi.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3c** `yh eko kapi laptop` [id:: eko-ktl-3c] [dependsOn:: eko-ktl-3b] ^eko-ktl-3c
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: motor/yolharitasi/eko/kapi.py, motor/yolharitasi/cli.py, tests/test_eko_kapi.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Paralel başlangıç [id:: eko-ktl-4] [dependsOn:: eko-ktl-3] ^eko-ktl-4
  - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
  - efor:: sonnet-medium
  - [ ] **4a** Paralel devir kartı [id:: eko-ktl-4a] ^eko-ktl-4a
    - kaynak:: [[F-0074 FAZ 2 Laptop katılım kapısı ikinci bilgisayar aynı depoya ve aynı]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [?] **5** Ortak depoyu Gitea'da aç ve aktar (varez/yol-haritasi) [id:: eko-ktl-5] ^eko-ktl-5
  - kabul:: git ls-remote git@gitea:varez/yol-haritasi.git main laptoptan ve masaüstünden satır döndürür
  - efor:: sonnet-medium
  - oncelik:: P1
  - dosyalar:: .yolharitasi.toml,docs/TASARIM.md
  - sade:: Laptopun bağlanacağı ortak depo yerel sunucuda henüz yok; açılıp proje oraya aktarılmalı.
  - bulundu:: eko-ktl-1b
  - soru:: Yeni maddelerde yer / sıra: EKO-DSK-2a sırasız olabilir: EKO-KTL-5 ile aynı dosya (docs/TASARIM.md), aralarında bağ yok; EKO-VRZ-1a sırasız olabilir: EKO-KTL-5 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok; MOT-KOS-122 sırasız olabilir: EKO-KTL-5 ile aynı dosya (.yolharitasi.toml), aralarında bağ yok (+1 madde daha). Ne yapılsın?
  - secenek:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
  - secenek:: Maddeler böyle kalsın
  - oneri:: Bulgudaki taşıma / sıra düzeltmesi yapılsın
