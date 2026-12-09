---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-CKR
kilometre: "[[FAZ 3 Ortak sözleşmeler ve çekirdek]]"
---
# FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça)

Amaç: harita kökü kod kökünden ayrılır, yh-kur projeye tam yh yerine kayıt yapar · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [ ] **6d** Uçtan uca [id:: eko-ckr-6d] [dependsOn:: eko-ckr-6c] ^eko-ckr-6d
  - ust:: eko-ckr-6
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - dosyalar:: tests/test_uzak_harita.py
  - efor:: sonnet-medium
  - oncelik:: P3
- [ ] **7a** `yh proje kaydol <yol>` [id:: eko-ckr-7a] ^eko-ckr-7a
  - ust:: eko-ckr-7
  - kaynak:: [[F-0082 yh-kur hâlâ projeye tam yh kuruyor]]
  - dosyalar:: motor/yolharitasi/proje.py, motor/yolharitasi/cli.py, tests/test_proje.py
  - efor:: sonnet-medium
  - oncelik:: P2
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
