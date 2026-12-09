---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-DOG
kilometre: "[[FAZ 9 Ortak doğrulama ve teslim]]"
---
# FAZ 9 Ortak doğrulama ve teslim

Amaç: Bütün kabul koşulları gerçek iki makinede kanıtlanır; teslim ve ekleme rehberi · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [ ] **1** Git ve ekip [id:: eko-dog-1] ^eko-dog-1
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - makine:: ana
  - [ ] **1a** Gerçek iki makine [id:: eko-dog-1a] ^eko-dog-1a
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **2** Ekosistem [id:: eko-dog-2] [dependsOn:: eko-dog-1] ^eko-dog-2
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - [ ] **2a** Proje geçişi, hata etkisi, yinelenmezlik, model ve kaynak [id:: eko-dog-2a] ^eko-dog-2a
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - sade:: senaryo başına kanıt
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **3** Kokpit gözle [id:: eko-dog-3] [dependsOn:: eko-dog-1] ^eko-dog-3
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - [ ] **3a** Kişi kontrolü [id:: eko-dog-3a] ^eko-dog-3a
    - kisi:: el
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Bilgi ve token [id:: eko-dog-4] [dependsOn:: eko-dog-1] ^eko-dog-4
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - [ ] **4a** Ölçüm raporu [id:: eko-dog-4a] ^eko-dog-4a
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - sade:: FAZ 5 tabanı ile karşılaştırma; değişmeyen dosya tekrar okunmuyor
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **5** Dosya sistemi ve yedek [id:: eko-dog-5] [dependsOn:: eko-dog-1] ^eko-dog-5
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - makine:: ana
  - [ ] **5a** C diski denetimi [id:: eko-dog-5a] ^eko-dog-5a
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - sade:: kanonik yerler, git fsck + log eşit, geri alma denemesi, orijinaller korunmuş
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **5b** Yedekten geri yükleme [id:: eko-dog-5b] [dependsOn:: eko-dog-5a] ^eko-dog-5b
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - sade:: Gitea dump ayrı yere geri yüklenir, depolar karşılaştırılır
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **6** Teslim [id:: eko-dog-6] [dependsOn:: eko-dog-2, eko-dog-3, eko-dog-4, eko-dog-5] ^eko-dog-6
  - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
  - efor:: sonnet-medium
  - [ ] **6a** Teslim raporu ve ekleme rehberi [id:: eko-dog-6a] ^eko-dog-6a
    - not:: Eksik analizi 2026-12-09: Ekosistem bitince .yolharitasi.toml [kos] `yalniz = ["EKO"]` satırı silinir (satırın kendi yorumu), FAZ 3–9 kilometre kapıları doğrulanır.
    - kaynak:: [[F-0081 FAZ 9 Ortak doğrulama ve teslim iki makinede kabul kanıtları]]
    - sade:: yeni proje / model / ajan / özellik ekleme adımları (TASARIM §32), son devir
    - dosyalar:: docs/TASARIM.md, yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
