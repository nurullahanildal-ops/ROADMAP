---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (18. parça)

- [ ] **137** Yazılım dışı şablonlar [id:: mot-bas-137] ^mot-bas-137
  - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
  - efor:: sonnet-medium
  - [ ] **137a** Web sitesi şablonu: içerik, tasarım, alan adı / barındırma, arama görünürlüğü, yayın; yayın kişi kapısında, test [id:: mot-bas-137a] ^mot-bas-137a
    - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
    - sade:: "Site yap" denince yh doğru başlıklarla ve sorularla plan kurar.
    - dosyalar:: sablonlar/web-sitesi/sablon.toml, tests/test_sablon_web.py
    - efor:: sonnet-medium
    - oncelik:: P3
  - [ ] **137b** Ticaret şablonu: pazar araştırması, ürün seçimi, tedarik, fiyat, içerik, mağaza / platform, satış sonrası, hesap; ilan / fiyat / para dış eylem, test [id:: mot-bas-137b] ^mot-bas-137b
    - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
    - dosyalar:: sablonlar/ticaret/sablon.toml, tests/test_sablon_ticaret.py
    - efor:: sonnet-medium
    - oncelik:: P3
  - [ ] **137c** İçerik şablonu: konu, üretim, görsel, takvim, paylaşım, ölçüm; paylaşım kişi kapısında, test [id:: mot-bas-137c] ^mot-bas-137c
    - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
    - sade:: İçerik üretip paylaşma işi de planlanır; paylaşım onaylı yapılır.
    - dosyalar:: sablonlar/icerik/sablon.toml, tests/test_sablon_icerik.py
    - efor:: sonnet-medium
    - oncelik:: P3
- [ ] **138** Şablon seçimi [id:: mot-bas-138] [dependsOn:: mot-bas-137] ^mot-bas-138
  - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
  - efor:: sonnet-medium
  - [ ] **138a** Başlangıç hattında şablon önerisi: nottan / amaçtan öneri, kişiye tek soru, test [id:: mot-bas-138a] ^mot-bas-138a
    - kaynak:: [[F-0059 Yazılım dışı proje şablonları web sitesi, ticaret, içerik]]
    - sade:: Yeni projede yh hangi şablonun uyduğunu kendisi önerir.
    - dosyalar:: motor/yolharitasi/hat.py, tests/test_sablon_secim.py
    - efor:: sonnet-medium
    - oncelik:: P3
- [ ] **139** Önlem: Gerçek projede güvenlik taraması sınama verisindeki sahte anahtarları kritik saydı [id:: mot-bas-139] ^mot-bas-139
  - oncelik:: P1
  - ders:: Gerçek projede güvenlik taraması sınama verisindeki sahte an
  - kaynak:: ders Gerçek projede güvenlik taraması sınama verisindeki sahte an
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: opus-high
- [ ] **140** Önlem: Kararsız test maddesinde kök kaynakta: dosyalar:: yalnız test yazınca yazma sınırı engeli [id:: mot-bas-140] ^mot-bas-140
  - oncelik:: P1
  - ders:: Kararsız test maddesinde kök kaynakta dosyalar yalnız test y
  - kaynak:: ders Kararsız test maddesinde kök kaynakta dosyalar yalnız test y
  - sade:: Derse karşı önlem koda ya da teste girer.
  - efor:: sonnet-medium
