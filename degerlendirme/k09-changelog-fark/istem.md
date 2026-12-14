# CHANGELOG denetimi bütün dosyaya bakıyor

`changelog.py` içindeki `yayimlanmamis_degisti(eski, yeni)` CHANGELOG'un yalnız yayımlanmamış bölümü değişti mi diye
bakmalı. Bugün bütün dosyayı karşılaştırıyor; eski sürüm bölümündeki bir düzeltme de "değişti" sayılıyor.

Kurallar:
- Bölüm `## [Yayımlanmamış]` ya da `## [Unreleased]` başlığıyla başlar (büyük/küçük harf fark etmez), bir sonraki
  `## ` başlığına ya da dosya sonuna kadar sürer.
- Satır sonu boşlukları ve boş satır farkı değişiklik sayılmaz.
- Yeni metinde bölüm yoksa False.
- Eski metinde bölüm yok, yenide dolu bir bölüm varsa True.
