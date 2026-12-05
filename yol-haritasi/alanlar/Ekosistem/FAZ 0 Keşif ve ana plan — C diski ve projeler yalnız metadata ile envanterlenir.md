---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-KSF
kilometre: "[[FAZ 0 Keşif ve ana plan]]"
---
# FAZ 0 Keşif ve ana plan

Amaç: C diski ve projeler yalnız metadata ile envanterlenir, projeler yh'ye bağlanır, mevcut planlar eşlenir

- [ ] **1** Envanter komutu [id:: eko-ksf-1] ^eko-ksf-1
  - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
  - dosyalar:: motor/yolharitasi/envanter.py, motor/yolharitasi/cli.py, tests/test_envanter.py
  - efor:: sonnet-medium
  - [ ] **1a** Metadata tarayıcı [id:: eko-ksf-1a] ^eko-ksf-1a
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: motor/yolharitasi/envanter.py, motor/yolharitasi/cli.py, tests/test_envanter.py
  - [ ] **1b** Çıktı ve ölçüm [id:: eko-ksf-1b] [dependsOn:: eko-ksf-1a] ^eko-ksf-1b
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: motor/yolharitasi/envanter.py, tests/test_envanter.py
- [ ] **2** Masaüstü gerçek envanteri [id:: eko-ksf-2] [dependsOn:: eko-ksf-1] ^eko-ksf-2
  - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
  - dosyalar:: yol-haritasi/rapor/
  - efor:: sonnet-medium
  - [ ] **2a** Tarama ve rapor [id:: eko-ksf-2a] ^eko-ksf-2a
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: yol-haritasi/rapor/
  - [ ] **2b** Sınıflandırma ve hedef önerisi [id:: eko-ksf-2b] [dependsOn:: eko-ksf-2a] ^eko-ksf-2b
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: yol-haritasi/rapor/
- [ ] **3** Projeleri bağla [id:: eko-ksf-3] [dependsOn:: eko-ksf-2] ^eko-ksf-3
  - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
  - dosyalar:: .yolharitasi.toml
  - efor:: sonnet-medium
  - [ ] **3a** Motor kaydı [id:: eko-ksf-3a] ^eko-ksf-3a
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: .yolharitasi.toml
- [ ] **4** Mevcut planların eşlenmesi [id:: eko-ksf-4] [dependsOn:: eko-ksf-3] ^eko-ksf-4
  - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
  - dosyalar:: docs/TASARIM.md, yol-haritasi/rapor/
  - efor:: sonnet-medium
  - [ ] **4a** Proje planları karşılaştırması [id:: eko-ksf-4a] ^eko-ksf-4a
    - kaynak:: [[F-0072 FAZ 0 Keşif ve ana plan C diski metadata envanteri, proje kaydı]]
    - efor:: sonnet-medium
    - oncelik:: P1
    - dosyalar:: docs/TASARIM.md, yol-haritasi/rapor/
