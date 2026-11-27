---
tur: alan
kategori: "[[Motor]]"
kod: MOT-GOR
efor: sonnet-medium
---
# Bilgi katmanı ve görünüm (2. parça)

- [ ] **4** yh-yapilanlar: koşularda yapılanların sade dilde raporu (F-0011) [id:: mot-gor-4] ^mot-gor-4
  - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - soru:: Tıklayınca dal seçme ve hayalet görünüm Obsidian Canvas'ta yapılamaz; harita hangi biçimde olsun?
  - secenek:: Kilometre taşı + alan + açık işler; bitenler tek özet kutusu
  - secenek:: Her madde
  - secenek:: Yalnız kilometre taşları ve alanlar
  - oneri:: Etkileşimli Harita.html (tarayıcıda açılır) + Harita.canvas sade özet
  - secenek:: Soldan sağa yol: kilometre taşları durak, Buradasın işareti
  - secenek:: Ortada proje, çevresinde alanlar (zihin haritası)
  - secenek:: Yukarıdan aşağı sade ağaç
  - secenek:: Madde eklenirken yazılır, eksikler yh-yapilanlar'da toplu dolar; kalıcı
  - secenek:: Yalnız yh-yapilanlar çalışınca
  - secenek:: Yalnız madde kapanırken
  - secenek:: Etkileşimli Harita.html (tarayıcıda açılır) + Harita.canvas sade özet
  - secenek:: Yalnız Canvas: her ana dal ayrı canvas, tıklayınca o açılır, hayalet yok
  - secenek:: Yalnız Harita.html
  - karar:: K-0068
  - [ ] **4a** Koşu sınırı: kos sur başlarken kos_sur_basla olayı; son koşu aralığı = son başla..bitti ya da şimdiye; sohbet içi kos için ardışık kos_kaydet bloğu; eski günlükte önceki kos_sur_bitti'den sonrası (test) [id:: mot-gor-4a] ^mot-gor-4a
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **4b** yh yapilanlar [--tum] toplayıcı: biten maddeler + amaç zinciri (madde › üst › alan › kilometre amacı), kanıt özeti, sorunlar, kararlar, iptal / askı, kapanmayanlar, ilerleme; amaca göre gruplu (test) [id:: mot-gor-4b] [dependsOn:: mot-gor-5a] ^mot-gor-4b
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **4c** Obsidian notu rapor/Yapılanlar.md ve Tüm yapılanlar.md: olgu bloğu kodun, sade anlatım bloğu ajanın ve korunur; terminal özeti en çok 10 satır (test) [id:: mot-gor-4c] ^mot-gor-4c
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **4d** Komut dosyaları yh-yapilanlar.md ve yh-tumyapilanlar.md: ne yapıldı / neden / ne kazandırdı; sade bölümde madde kodu, dosya yolu, fonksiyon adı yok, terim Sözlük.md'den (test: sade bölüm denetimi) [id:: mot-gor-4d] [dependsOn:: mot-gor-5a] ^mot-gor-4d
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **4e** Uçtan uca: örnek kasada koşu sonrası iki komut, iki not güncel, dogrula temiz (test) [id:: mot-gor-4e] [dependsOn:: mot-gor-4f] ^mot-gor-4e
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **4f** Harita otomatik açılsın: yh-yapilanlar ve yh-tumyapilanlar sonunda yh-agac haritası Obsidian'da açılır (eklentinin obsidian:// adresi, K-0067); --acma ile kapanır; açılamazsa adres yazılır, komut düşmez (test) [id:: mot-gor-4f] [dependsOn:: mot-gor-5d] ^mot-gor-4f
    - kabul:: iki komut sonunda yh-agac haritası açılır; --acma ile açılmaz; açma hatası komutu düşürmez (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
- [ ] **5** Sunum haritası: yh-agac eklentisi genişler + sade Harita.canvas, aynı veriden (K-0067); nerede olduğumuz ve ne kadar kaldığı renk, çizgi, işaretle okunur (F-0011) [id:: mot-gor-5] ^mot-gor-5
  - kabul:: eklenti ve canvas aynı sunum verisinden çizilir; token harcamaz; kişi görsel denemede onaylar
  - boyut:: L
  - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [x] **5a** Sade satır: maddeye kalıcı sade:: alanı (tek satır, en çok 90 karakter, madde kodu / dosya yolu / fonksiyon adı yok); yh ekle --sade; fikir yerleştirme karttan alır; yh sade eksik listesi ve yh sade yaz; dogrula biçim denetimi (test) [id:: mot-gor-5a] ^mot-gor-5a
    - kabul:: sade:: yazılır, okunur, kurala uymayan dogrula uyarısı; eksik listesi doğru (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
    - kanit:: test: 390 test OK (tests/test_sadesatir.py 7 yeni: kural, yaz/oku, ekle --sade, dogrula uyarısı, eksik listesi, cli, fikir karttan) · ruff temiz · mypy temiz
  - [x] **5b** Ana dallar: projeye göre işlevsel kategoriler (örnek arayüz / işleyiş / veri / kurulum); alan → ana dal eşlemesi ayarda; ajan önerir, kişi bir kez onaylar; eşlemesiz yeni alan dogrula uyarısı (test) [id:: mot-gor-5b] ^mot-gor-5b
    - kabul:: eşleme okunur, eksik eşleme uyarı; öneri tek soruda kişiye (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
    - kanit:: test: 396 test OK (tests/test_anadal.py 6 yeni: eşleme okunur, eksik / fazla alan uyarısı, öneri+onay yazımı, tek soru, cli) · ruff temiz · mypy temiz
  - [ ] **5c** Sunum verisi: eklentinin okuduğu _durum/agac.json genişler: ana dal › alan › madde, durum, ilerleme, kilometre durağı, sade satır, bağımlılık, şu anki madde; uret ile yenilenir, eski alanlar korunur (test) [id:: mot-gor-5c] [dependsOn:: mot-gor-5a, mot-gor-5b] ^mot-gor-5c
    - kabul:: agac.json haritayla tutarlı; yüzdeler devir kartıyla aynı; eski eklenti alanları bozulmaz (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
  - [ ] **5d** yh-agac eklentisi sunum görünümü (Harita.html yazılmaz, K-0067): soldan sağa yol (geçilen durak yeşil, Buradasın işareti, ilerisi gri), ana dal şeritleri, her madde; ana dala tıkla diğerleri hayalet (saydam), alt dala tıkla yalnız maddeleri; renk anahtarı, genel ve dal yüzdesi, sade satır üstte, kod yalnız üzerine gelince; var olan sürükleme, not açma, canlı vurgu korunur; obsidian:// adresiyle açılır (test: tests/js node sınaması) [id:: mot-gor-5d] [dependsOn:: mot-gor-5c] ^mot-gor-5d
    - kabul:: seçim, hayalet, içe inme, Buradasın node sınamasında geçer; eski sınamalar yeşil; dış istek yok (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
    - dosyalar:: eklenti/yh-agac/main.js,tests/js/agac_sinama.js
  - [ ] **5e** Harita.canvas sade özet: not kutuları yerine sade metin kutuları, yol düzeni, durum renkleri, ilerleme çubuğu, Buradasın işareti, renk anahtarı, bağımlılık okları; tek sıraya 5000 px yayılma yok (test: genişlik / yükseklik oranı) [id:: mot-gor-5e] [dependsOn:: mot-gor-5c] ^mot-gor-5e
    - kabul:: canvas metin kutulu, oran sınırında, Buradasın tek (test)
    - kaynak:: [[F-0011 yh-yapilanlar koşularda yapılanların sade dilde ra]]
