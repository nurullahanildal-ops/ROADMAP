---
tur: alan
kategori: "[[Motor]]"
kod: MOT-BAS
efor: opus-high
---
# Başlangıç hattı (11. parça)

- [x] **68b** Sorgu başvuru belgesi: yük taşıyan seçimde ADR kuralı ve yarım hat ayrımı yazılsın [id:: mot-bas-68b] [dependsOn:: mot-bas-68a] ^mot-bas-68b
  - ust:: mot-bas-68
  - kabul:: sorgula.md yük taşıyan seçimde ADR girer, hat:: yarim adımları girmez diye söyler; belge testi yeşil
  - boyut:: S
  - efor:: sonnet-low
  - dosyalar:: skills/yh/reference/sorgula.md
  - sade:: Kullanıcıya gösterilen yönerge yeni seçim kuralını anlatır.
  - kanit:: test: 11 tests OK (test_sorgu, test_hat_bolum, test_sorgu_tara_adr); dosya: skills/yh/reference/sorgula.md
- [ ] **71a** Sinyal tablosu `arac_sinyal.py` (kanca, MCP, LSP, alt ajan, skill; kategori ≤2; kurulu olan atlanır) ve test [id:: mot-bas-71a] ^mot-bas-71a
  - ust:: mot-bas-71
  - kaynak:: [[F-0037 Araç denetimi v2 proje analizine göre gerekli ve gereksiz araç]]
  - efor:: sonnet-medium
- [ ] **71b** Envanter: proje kancaları, skill'ler, ajanlar; kullanıcı düzeyi salt okunur öneri ve test [id:: mot-bas-71b] ^mot-bas-71b
  - ust:: mot-bas-71
  - kaynak:: [[F-0037 Araç denetimi v2 proje analizine göre gerekli ve gereksiz araç]]
  - efor:: sonnet-medium
- [ ] **71c** Projenin kendi oturum kayıtlarından araç başına kullanım sayımı (takvim sınırı yok, kayıt yoksa ölçülemedi) ve test [id:: mot-bas-71c] ^mot-bas-71c
  - ust:: mot-bas-71
  - kaynak:: [[F-0037 Araç denetimi v2 proje analizine göre gerekli ve gereksiz araç]]
  - efor:: sonnet-medium
- [ ] **71d** Karar kuralı: gerekli → koru; gerekli değil ve kullanılmıyor → kapat; belirsiz → koru (K-0194) ve test [id:: mot-bas-71d] ^mot-bas-71d
  - ust:: mot-bas-71
  - kaynak:: [[F-0037 Araç denetimi v2 proje analizine göre gerekli ve gereksiz araç]]
  - efor:: sonnet-medium
- [ ] **71e** Çıktı biçimi (profil + kategori), tek onay turu, yarım ve yeni hatta bağlama, hat.md ve TASARIM güncel, uçtan uca test [id:: mot-bas-71e] ^mot-bas-71e
  - ust:: mot-bas-71
  - kaynak:: [[F-0037 Araç denetimi v2 proje analizine göre gerekli ve gereksiz araç]]
  - efor:: sonnet-medium
- [ ] **72** Yapay görünümlü arayüz denetimi [id:: mot-bas-72] ^mot-bas-72
  - kaynak:: [[F-0039 Yapay görünümlü arayüz denetimi]]
  - efor:: sonnet-medium
  - [ ] **72a** İz listesi verisi (görsel + metin) ve CC BY 4.0 atıf satırı [id:: mot-bas-72a] ^mot-bas-72a
    - kaynak:: [[F-0039 Yapay görünümlü arayüz denetimi]]
    - efor:: sonnet-medium
  - [ ] **72b** `yh hat kararlar iz`: dosya:satır tarayıcı ve ağır / hafif / temiz derecesi, test [id:: mot-bas-72b] ^mot-bas-72b
    - kaynak:: [[F-0039 Yapay görünümlü arayüz denetimi]]
    - efor:: sonnet-medium
  - [ ] **72c** Türkçe metin izleri sözlüğü, İngilizce ayrı, test [id:: mot-bas-72c] ^mot-bas-72c
    - kaynak:: [[F-0039 Yapay görünümlü arayüz denetimi]]
    - efor:: sonnet-medium
  - [ ] **72d** Yön istemine ad değiştir testi ve yasak sözcükler; düzeltmenin tasarım skill'ine devri, yeni ve yarım hatta bağlama [id:: mot-bas-72d] ^mot-bas-72d
    - kaynak:: [[F-0039 Yapay görünümlü arayüz denetimi]]
    - efor:: sonnet-medium
- [ ] **73** Sorgu düzeltmesi: MOT-BAS-2i sade özeti yanıltıcı: yarım proje zincirinin 'gerçek bir projenin kop [id:: mot-bas-73] ^mot-bas-73
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
- [ ] **74** Sorgu düzeltmesi: Aynı denetim bulgusu (MOT-BAS-2i kanıtı yapay) en az üç kez düzeltme maddesine ç [id:: mot-bas-74] ^mot-bas-74
  - efor:: sonnet-medium
  - bulundu:: mot-bas-2i
