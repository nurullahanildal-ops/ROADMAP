---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (16. parça)

- [x] **91a** Geçmiş isabet ipucu ve bir kez sınır genişletme kodunu doğrula [id:: mot-kos-91a] ^mot-kos-91a
  - ust:: mot-kos-91
  - kabul:: test_sinir_genislet_91 ve test_kos geçer; ruff/mypy temiz; paket ipucu dosya_ogren çıktısını içerir
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/dosya_ogren.py,motor/yolharitasi/kos.py,tests/test_sinir_genislet_91.py
  - sade:: Yazılmış düzeltmenin testlerle gerçekten çalıştığını gösterir.
  - oncelik:: P2
  - kanit:: test_sinir_genislet_91 + test_kos: 202 test OK (97.9s); ruff temiz; mypy 135 dosya temiz; kos.paket satır 607 dosya_ogren.ogren çıktısını 'okunması muhtemel (geçmiş isabet)' satırına koyar, test_paket_ogrenilen_satiri_ve_isabet_sayar doğrular
- [x] **91b** İşçi belgesine 'ilk yazma sınırı ihlali bir kez otomatik genişletilir' kuralını ekle [id:: mot-kos-91b] [dependsOn:: mot-kos-91a] ^mot-kos-91b
  - ust:: mot-kos-91
  - kabul:: yh-isci.md yazma sınırı satırında genişletme kuralı var; korunan yol olduğundan kişi/sürücü onayıyla yazıldı
  - boyut:: S
  - efor:: sonnet-low
  - dosyalar:: .claude/agents/yh-isci.md
  - sade:: İşçiye, listede olmayan dosyaya ilk yazışta işin bir kez genişletildiğini anlatır.
  - oncelik:: P3
  - soru:: MOT-KOS-91b İşçiye, listede olmayan dosyaya ilk yazışta işin bir kez genişletildiğini anlatır: bu iş korunan dosyaya dokunuyor (.claude/agents/yh-isci.md). Koşu bu işi şimdi yapsın mı; onaylıyor musun? (verilirse maddeye `onay:: kisi` yazılır); onaylıyor musun?
  - sorun:: S-0067
  - secenek:: Evet, yap: yh-isci.md yazma sınırı satırında genişletme kuralı var
  - secenek:: Bekle: .claude/agents/yh-isci.md için önce planı göster
  - secenek:: Hayır: İşçiye, listede olmayan dosyaya ilk yazışta işin… yapılmasın
  - oneri:: Evet, yap: yh-isci.md yazma sınırı satırında genişletme kuralı var
  - karar:: K-0249
  - onay:: kişi 2026-12-03: Evet, yap: yh-isci.md yazma sınırı satırında genişletme kuralı var (panelden, 2026-12-03) (K-0249)
  - kanit:: yh-isci.md yazma sınırı satırına bir kez otomatik genişletme kuralı eklendi (kos._sinir_genislet ile uyumlu: ikinci ihlal/korunan yol/listesiz madde genişlemez); kişi onayı K-0249; test_belge_test_kurali_94 + test_kos: 198 test OK (99.7s); ruff temiz; CRLF 0
- [x] **91c** Dosya ipucu isabetini yeni koşularda yeniden ölç [id:: mot-kos-91c] [dependsOn:: mot-kos-91b] ^mot-kos-91c
  - ust:: mot-kos-91
  - kabul:: düzeltme sonrası en az 20 kos ölçümünde önerilen∩okunan medyanı > 0 ve ortak=0 oranı %69'un altında; sayılar kanıtta
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/dosya_ogren.py,tests/test_sinir_genislet_91.py
  - sade:: Düzeltmeden sonra işçiye verilen dosya önerilerinin tutup tutmadığını sayarak gösterir.
  - oncelik:: P3
  - kanit:: ölçüm olaylar.jsonl kos_kaydet/kos_deneme isabet: düzeltme sonrası (2026-12-03T18:37 sonrası, ipucu etkin) 25 ölçüm: önerilen medyan 3, önerilen∩okunan (ortak) medyan 2, ortak=0 oranı 5/25 = %20 (<%69); öncesi 121 ölçüm: önerilen medyan 0, ortak medyan 0, ortak=0 %73.6 · test 6/6 tests/test_sinir_genislet_91.py
- [x] **96** Sağlık turunu sürücü döngüsüne bağla: işçi pid'i yuvaya yazılır, tur her birkaç dakikada koşar [id:: mot-kos-96] ^mot-kos-96
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/esdongu.py, tests/test_esdongu_71c.py, motor/yolharitasi/kos.py
  - sade:: Takılan ajan temizliği kendiliğinden, koşu sırasında düzenli çalışsın.
  - bulundu:: mot-kos-93b
  - oncelik:: P3
  - kanit:: test 9/9 tests/test_esdongu_71c.py (5 yeni: başta+iş sürerken tur, kapalı, tur hatası, ölü yuva gerçek turla temizlenir, işçi pid yuvaya yazılır) · etkilenen 229 test OK (2 skip) · dosya: motor/yolharitasi/esdongu.py · dosya: motor/yolharitasi/kos.py · ruff/mypy temiz
