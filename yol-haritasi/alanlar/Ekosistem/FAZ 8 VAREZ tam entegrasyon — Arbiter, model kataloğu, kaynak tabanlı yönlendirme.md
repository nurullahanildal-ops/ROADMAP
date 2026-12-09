---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-VRZ
kilometre: "[[FAZ 8 VAREZ tam entegrasyon]]"
---
# FAZ 8 VAREZ tam entegrasyon

Amaç: Arbiter, model kataloğu, kaynak tabanlı yönlendirme, Jarvis köprüsü, çapraz proje sorun · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [ ] **1** VAREZ haritasına devret [id:: eko-vrz-1] ^eko-vrz-1
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **1a** Motor fikirleri [id:: eko-vrz-1a] ^eko-vrz-1a
    - not:: Eksik analizi 2026-12-09: Varez Şirket deposunda .yolharitasi.toml var ama bu haritada [[motor]] kaydı yok (yalnız Doublepc). Önce kayıt; VAREZ deposuna yazan `yh fikir --motor` adımı kişi onayıyla.
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: .yolharitasi.toml
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **2** Kaynak adaptörü [id:: eko-vrz-2] [dependsOn:: eko-vrz-1] ^eko-vrz-2
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **2a** Arbiter okuma [id:: eko-vrz-2a] ^eko-vrz-2a
    - not:: Eksik analizi 2026-12-09: arbiter `varez/resources/arbiter.py` içinde snapshot(), need_for(kind), fits(need, snap) var; Varez kökü ayardan ([[motor]] kok) okunur, sabit yol yok.
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/eko/kaynak.py, tests/test_eko_kaynak.py
    - efor:: sonnet-medium
    - oncelik:: P1
    - makine:: ana
- [ ] **3** Model kataloğu [id:: eko-vrz-3] [dependsOn:: eko-vrz-1] ^eko-vrz-3
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **3a** Tarayıcı [id:: eko-vrz-3a] ^eko-vrz-3a
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/eko/model.py, tests/test_eko_model.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3b** Katalog ve yineleme [id:: eko-vrz-3b] [dependsOn:: eko-vrz-3a] ^eko-vrz-3b
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/eko/model.py, yol-haritasi/eko/modeller.toml, tests/test_eko_model.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Kaynak tabanlı yönlendirme [id:: eko-vrz-4] [dependsOn:: eko-vrz-2, eko-vrz-3] ^eko-vrz-4
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **4a** Dağıtım [id:: eko-vrz-4a] ^eko-vrz-4a
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/eko/koordinator.py, tests/test_eko_koord.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **5** Jarvis köprüsü [id:: eko-vrz-5] [dependsOn:: eko-vrz-1] ^eko-vrz-5
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **5a** Jarvis → yh [id:: eko-vrz-5a] ^eko-vrz-5a
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/cli.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **6** Çapraz proje sorun yürütme [id:: eko-vrz-6] [dependsOn:: eko-vrz-4] ^eko-vrz-6
  - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
  - efor:: sonnet-medium
  - [ ] **6a** Tek sorun, bağlı doğrulama [id:: eko-vrz-6a] ^eko-vrz-6a
    - kaynak:: [[F-0080 FAZ 8 VAREZ tam entegrasyon kaynak adaptörü]]
    - dosyalar:: motor/yolharitasi/eko/grafik.py, motor/yolharitasi/eko/koordinator.py, tests/test_eko_koord.py
    - efor:: sonnet-medium
    - oncelik:: P1
