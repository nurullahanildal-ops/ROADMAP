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
- [x] **54** Karar notu dosya adına görünen yazar adı girmesin; bekçi dosya adı testleri açık kimlik istisnasını tanısın [id:: mot-kos-54] ^mot-kos-54
  - efor:: sonnet-medium
  - sade:: Yazar adı karar dosyasının adına geçince iki koruma testi kırılıyor.
  - bulundu:: yay-her-1n-3
  - kanit:: test 1497/1497 tam koşu OK; tests/test_karar_adi_kimlik 3/3 (yeni dosya adı istisna testi); dosya: tests/test_bekci.py ve tests/test_kasa_temiz.py dosya adı denetimi gizlilik.serbest_mi + kamu_kimligi; dosya adından ad atma MOT-HRT-42 c8313b0'da yapılmıştı; ruff + mypy temiz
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
  - bulunan:: 1/1
- [x] **57** İstek I-0004: sorun S-0040 için çözüm üret [id:: mot-kos-57] ^mot-kos-57
  - oncelik:: P0
  - kaynak:: istek I-0004
  - sade:: Panelden gelen sorun isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-kos-49b
  - kanit:: test 1309 koşuldu, yalnız önceden var olan 4 hata (bekci, webview x2, kasa_temiz; kos onceki-test listesinde); yeni test_rapor_durum_panel_ayni_satirlar geçti; ruff temiz; mypy temiz; dosya: motor/yolharitasi/haritaveri.py, tests/test_kos_sonu_ozeti.py — panel koşu sonu satırları artık kos.sonu_ozeti'nden; 49b'nin testi yazıldı
- [x] **58** İstek I-0007: hata MOT-KOS-56 için çözüm üret [id:: mot-kos-58] ^mot-kos-58
  - oncelik:: P0
  - kaynak:: istek I-0007
  - sade:: Panelden gelen hata isteği çözülür.
  - efor:: sonnet-medium
  - bulundu:: mot-kos-56
  - kanit:: test 5/5 (tests.test_kanit_dosya); dosya: tests/test_kanit_dosya.py; kanıt denetimi boşluklu yol, tırnaklı yol ve kimlik öneki (kararlar/K-0071) kabul ediyor; MOT-KOS-56 kanıtı artık geçer; ruff temiz, mypy 97 dosya temiz; tam takımdaki kırmızılar ilgisiz (K-0124 dosya adı, webview, zamanlama)
