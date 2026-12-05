---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-DSK
kilometre: "[[FAZ 6 C diski ve fiziksel düzen]]"
---
# FAZ 6 C diski ve fiziksel düzen

Amaç: Manifestli, hash doğrulamalı, geri alınabilir, onaylı taşıma ile C:\VAREZ-SIRKET\ düzeni

- [ ] **1** Manifest motoru [id:: eko-dsk-1] ^eko-dsk-1
  - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
  - efor:: sonnet-medium
  - [ ] **1a** Manifest [id:: eko-dsk-1a] ^eko-dsk-1a
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - dosyalar:: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **1b** Doğrula-kopyala-karşılaştır [id:: eko-dsk-1b] [dependsOn:: eko-dsk-1a] ^eko-dsk-1b
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - dosyalar:: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **1c** Junction / symlink kapısı [id:: eko-dsk-1c] [dependsOn:: eko-dsk-1b] ^eko-dsk-1c
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - sade:: bulunursa durur, kişiye sorar
    - dosyalar:: motor/yolharitasi/eko/tasima.py, tests/test_eko_tasima.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **2** Çalışma merkezi iskeleti [id:: eko-dsk-2] ^eko-dsk-2
  - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
  - efor:: sonnet-medium
  - [ ] **2a** C:\VAREZ-SIRKET\ [id:: eko-dsk-2a] ^eko-dsk-2a
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - dosyalar:: docs/TASARIM.md
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **3** Onaylı taşıma dalgaları [id:: eko-dsk-3] [dependsOn:: eko-dsk-1, eko-dsk-2] ^eko-dsk-3
  - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
  - efor:: sonnet-medium
  - [ ] **3a** Mutlak yol etkisi [id:: eko-dsk-3a] ^eko-dsk-3a
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3b** Dalga 1 küçük depolar [id:: eko-dsk-3b] [dependsOn:: eko-dsk-3a] ^eko-dsk-3b
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - sade:: kişi onayıyla 2–3 küçük depo; manifest → kopya → hash → test → git log eşit; eski yerinde
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3c** Dalga 2 Varez Şirket → 01-VAREZ-MOTORU [id:: eko-dsk-3c] [dependsOn:: eko-dsk-3b] ^eko-dsk-3c
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - sade:: servisler (LM Studio, tray, görevler) durur, taşınır, yollar, test, başlatılır
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3d** Dalga 3 ROADMAP → 00-YOL-HARITASI\ROADMAP [id:: eko-dsk-3d] [dependsOn:: eko-dsk-3c] ^eko-dsk-3d
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - sade:: en son; Claude hafıza klasörü, hook yolları, eklenti, kos görevleri
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3e** Ortak varlıklar ve referanslar [id:: eko-dsk-3e] [dependsOn:: eko-dsk-3b] ^eko-dsk-3e
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Eski kaynak [id:: eko-dsk-4] [dependsOn:: eko-dsk-3] ^eko-dsk-4
  - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
  - efor:: sonnet-medium
  - [ ] **4a** Onaylı temizlik listesi [id:: eko-dsk-4a] ^eko-dsk-4a
    - kaynak:: [[F-0078 FAZ 6 C diski ve fiziksel düzen manifest]]
    - sade:: doğrulanmış her kaynak için tek tek kişi onayı; otomatik silme yok
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
