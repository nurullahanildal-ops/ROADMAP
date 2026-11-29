---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (10. parça)

- [x] **53** Sürücü: bağımlılığı açık [/] madde sırayı kilitlemez, geri bırakılır [id:: mot-kos-53] ^mot-kos-53
  - efor:: sonnet-medium
  - sade:: Erken başlamış ama önündeki iş bitmemiş madde koşuyu durdurmaz, geri sıraya konur.
  - bulundu:: mot-kos-49b
  - kanit:: test: test_kos 90/90; tam takım 1068, 2 kırık önceden var (K-0124 dosya adında kişi adı: test_bekci, test_kasa_temiz); yeni test düzeltmesiz DUR verir; ruff + mypy temiz; commit yok
- [ ] **54** Karar notu dosya adına görünen yazar adı girmesin; bekçi dosya adı testleri açık kimlik istisnasını tanısın [id:: mot-kos-54] ^mot-kos-54
  - efor:: sonnet-medium
  - sade:: Yazar adı karar dosyasının adına geçince iki koruma testi kırılıyor.
  - bulundu:: yay-her-1n-3
- [x] **55** Panel: sorun özet şeridini çiz (veri sorunlar.ozet hazır; harita/kokpit.js) [id:: mot-kos-55] ^mot-kos-55
  - efor:: sonnet-medium
  - sade:: Sorun sağlığı sayıları panelde şerit olarak görünsün.
  - bulundu:: mot-kos-47
  - oncelik:: P2
  - kanit:: test 13/13 tests.test_harita_kokpit (yeni test_sorun_ozet_seridi); dosya: harita/kokpit.js; dosya: tests/test_harita_kokpit.py
- [x] **56** Token ölçümü: büyük yarım projede 'nerede kaldık / sıradaki iş' motorlu ve motorsuz; okunan token karşılaştırılır, sonuç K-0071'e yazılır; o güne dek K-0071 doğrulanmamış [id:: mot-kos-56] ^mot-kos-56
  - kabul:: iki ölçüm sayısı ve fark karar notunda
  - efor:: sonnet-medium
  - oncelik:: P1
  - kaynak:: K-0155
  - sade:: Token tasarrufu sayıyla ölçülür.
  - kanit:: ölçüm: motorlu 2444 bayt ≈611 token; motorsuz grep 19630 bayt ≈4900 token, tam okuma 375621 bayt ≈94000 token; fark 8-150 kat, karar K-0071 notuna yazıldı
