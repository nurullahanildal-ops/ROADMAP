---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-BYN
kilometre: "[[FAZ 4 Ortak beyin ve beceriler]]"
---
# FAZ 4 Ortak beyin ve beceriler

Amaç: Genel ve proje beyinleri, Skills/MCP/Hooks merkezi envanteri, ajan başına beceri · Kısıt (K-0403): eko kodu isteğe bağlı, makine adı / adres / port / kişisel yol sabiti yok, ayardan okunur; yalnız maddeye bağlı testleri koş, tam takım yok.

- [ ] **1** Beyin modeli [id:: eko-byn-1] ^eko-byn-1
  - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
  - efor:: sonnet-medium
  - [ ] **1a** Genel beyin [id:: eko-byn-1a] ^eko-byn-1a
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: eko/beyin/GENEL.md
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **1b** Proje beyni şablonu ve denetim [id:: eko-byn-1b] [dependsOn:: eko-byn-1a] ^eko-byn-1b
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: motor/yolharitasi/eko/beyin.py, motor/yolharitasi/cli.py, tests/test_eko_beyin.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **1c** Proje beyinlerini güncelle [id:: eko-byn-1c] [dependsOn:: eko-byn-1b] ^eko-byn-1c
    - kisi:: onay
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - sade:: proje başına fark önerisi; başka depoya yazma her projede kişi onayı
    - dosyalar:: yol-haritasi/rapor/
    - efor:: sonnet-medium
    - oncelik:: P1
    - makine:: ana
- [ ] **2** Skills / MCP / Hooks kataloğu [id:: eko-byn-2] ^eko-byn-2
  - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
  - efor:: sonnet-medium
  - [ ] **2a** Envanter [id:: eko-byn-2a] ^eko-byn-2a
    - not:: Eksik analizi 2026-12-09: arac_envanter.py (`yh arac`) skill / ajan / MCP / kanca envanterini zaten çıkarıyor; yeniden yazma, onu eko/yetenek.py'den çağır ve kayda dök.
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **2b** Yineleme [id:: eko-byn-2b] [dependsOn:: eko-byn-2a] ^eko-byn-2b
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - sade:: aynı ad / hash / işlev → rapor; ortak skill tek kaynakta; otomatik silme yok
    - dosyalar:: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
    - efor:: sonnet-medium
    - oncelik:: P1
  - [ ] **2c** Ajan → beceri eşlemesi [id:: eko-byn-2c] [dependsOn:: eko-byn-2b] ^eko-byn-2c
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: motor/yolharitasi/eko/yetenek.py, yol-haritasi/eko/ajanlar.toml, tests/test_eko_yetenek.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **3** Hafıza ve ders kapsamı [id:: eko-byn-3] [dependsOn:: eko-byn-1] ^eko-byn-3
  - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
  - efor:: sonnet-medium
  - [ ] **3a** Kapsam genişler [id:: eko-byn-3a] ^eko-byn-3a
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: motor/yolharitasi/kalip.py, tests/test_ders_kapsam.py
    - efor:: sonnet-medium
    - oncelik:: P1
- [ ] **4** Hooks merkezi [id:: eko-byn-4] [dependsOn:: eko-byn-2] ^eko-byn-4
  - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
  - efor:: sonnet-medium
  - [ ] **4a** Olay-hook eşlemesi [id:: eko-byn-4a] ^eko-byn-4a
    - kaynak:: [[F-0076 FAZ 4 Ortak beyin ve beceriler genel beyin, proje beyinleri]]
    - dosyalar:: motor/yolharitasi/eko/yetenek.py, tests/test_eko_yetenek.py
    - efor:: sonnet-medium
    - oncelik:: P1
