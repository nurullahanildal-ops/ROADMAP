---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-IDX
kilometre: "[[FAZ 5 Bilgi indeksi ve token]]"
---
# FAZ 5 Bilgi indeksi ve token

Amaç: Değişim algılayan katmanlı indeks, hata bağlamı, okuma ölçümü · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [ ] **1** Taban ölçüm [id:: eko-idx-1] ^eko-idx-1
  - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
  - efor:: sonnet-medium
  - [ ] **1a** Okuma ölçümü [id:: eko-idx-1a] ^eko-idx-1a
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: motor/yolharitasi/olcum.py, motor/yolharitasi/eko/okuma.py, tests/test_eko_okuma.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **1b** Taban [id:: eko-idx-1b] [dependsOn:: eko-idx-1a] ^eko-idx-1b
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
    - not:: ilgili: YAY-HER-13 (aynı ölçüm yöntemi; bağımlılık değil)
- [ ] **2** Metadata / hash indeksi [id:: eko-idx-2] ^eko-idx-2
  - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
  - efor:: sonnet-medium
  - [ ] **2a** İlk indeks [id:: eko-idx-2a] ^eko-idx-2a
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **2b** Artımlı [id:: eko-idx-2b] [dependsOn:: eko-idx-2a] ^eko-idx-2b
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - sade:: git diff --name-only + mtime / boyut; değişmeyen dosya okunmaz (test)
    - dosyalar:: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **2c** Modül ve import haritası [id:: eko-idx-2c] [dependsOn:: eko-idx-2b] ^eko-idx-2c
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - sade:: Python ast, JS import / require, toml / json referansları → grafik kenarı
    - dosyalar:: motor/yolharitasi/eko/indeks.py, tests/test_eko_indeks.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **2d** Sembol indeksi [id:: eko-idx-2d] [dependsOn:: eko-idx-2c] ^eko-idx-2d
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: motor/yolharitasi/eko/indeks.py, motor/yolharitasi/cli.py, tests/test_eko_indeks.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **3** Katmanlı bağlam [id:: eko-idx-3] [dependsOn:: eko-idx-2] ^eko-idx-3
  - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
  - efor:: sonnet-medium
  - [ ] **3a** 0–4 katman [id:: eko-idx-3a] ^eko-idx-3a
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: motor/yolharitasi/eko/baglam.py, motor/yolharitasi/katman.py, tests/test_eko_baglam.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **3b** Hata bağlamı [id:: eko-idx-3b] [dependsOn:: eko-idx-3a] ^eko-idx-3b
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - dosyalar:: motor/yolharitasi/eko/baglam.py, motor/yolharitasi/cli.py, tests/test_eko_baglam.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Büyük ağaç ve uç durum testleri [id:: eko-idx-4] [dependsOn:: eko-idx-2] ^eko-idx-4
  - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
  - efor:: sonnet-medium
  - [ ] **4a** 100k dosya [id:: eko-idx-4a] ^eko-idx-4a
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - sade:: ilk ve artımlı süre; Windows yol uç durumları
    - dosyalar:: tests/test_eko_indeks_buyuk.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **5** Tasarruf karşılaştırması [id:: eko-idx-5] [dependsOn:: eko-idx-1, eko-idx-3] ^eko-idx-5
  - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
  - efor:: sonnet-medium
  - [ ] **5a** Gerçek karşılaştırma [id:: eko-idx-5a] ^eko-idx-5a
    - kaynak:: [[F-0077 FAZ 5 Bilgi indeksi ve token metadata hash indeksi]]
    - sade:: aynı 3 görev indeksle; okunan bayt / token farkı; vektör DB kararı ancak ölçümle
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
