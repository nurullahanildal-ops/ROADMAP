---
tur: alan
kategori: "[[Ekosistem]]"
kod: EKO-DSK
kilometre: "[[FAZ 6 C diski ve fiziksel düzen]]"
---
# FAZ 6 C diski ve fiziksel düzen (4. parça)

- [x] **32** Kopyasız karantina: kök artığı klasör ve tek dosya için manifestli yeniden adlandırma [id:: eko-dsk-32] ^eko-dsk-32
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/eko/tasima.py,tests/test_eko_tasima.py
  - sade:: Kök artıklarını kopyasız, tek dosya dahil, geri alınır biçimde karantinaya almak.
  - kuyruk:: sonra
  - bulundu:: eko-dsk-28
  - oncelik:: P0
  - sorun:: S-0207
  - kanit:: test 46/46 tests/test_eko_tasima.py + tests/test_altsurec_kodlama.py · ruff/mypy temiz · tasima.py artik_karantinaya_al / artik_geri_al; gerçek dosya taşınmadı, A listesini kişi onaylayacak
- [x] **33** C kökü karantinasını kesin sil (2026-12-17 sonrası, ayrı onay) [id:: eko-dsk-33] ^eko-dsk-33
  - efor:: sonnet-medium
  - dosyalar:: yol-haritasi/rapor/eko-dsk-28-c-koku-artiklari.md
  - sade:: Bir hafta bekleyen C kökü artıkları kişi onayıyla kalıcı silinir
  - kuyruk:: sonra
  - bulundu:: eko-dsk-28
  - karar:: K-0857
  - kisi:: onay
  - kabul:: En erken 2026-12-17. Yalnız rapordaki 10 karantina klasörü ve kayıtları silinir; öncesinde kayıtlara göre sha256 yeniden doğrulanır, kişi onayı alınır. Aynı dizindeki öteki karantinalara dokunulmaz.
  - onay:: kişi 2026-12-10 panelden: onay
  - oncelik:: P3
  - sorun:: S-0211
  - bekle:: 2026-12-17 tarihi, sonra kişinin kesin silme onayı
  - kanit:: kişi: 2026-12-19 seçenek 3 onayı; 112/112 sha256 doğrulandı (0 hata, 38974936 bayt); 10 C kökü karantina klasörü ve 10 json kalıcı silindi
- [x] **34** Kapı düzeltmesi: FAZ 6 sırası 7 olsun, kapanış denetimi temizlik listesini beklemesin [id:: eko-dsk-34] ^eko-dsk-34
  - kabul:: FAZ 6 kilometre notunda sira: 7 (FAZ 6-C ve FAZ 8 ile eşit); EKO-DSK-22 dependsOn listesinden eko-dsk-4a çıkar (4a FAZ 6-C'de, sira 7; eski bağ FAZ 6'yı hiç kapatmıyordu); TASARIM fazlar tablosunda FAZ 6 sira 7; yh sor neden_bekliyor EKO-BYN-1a artık faz kapısı demez; yh dogrula temiz
  - efor:: sonnet-low
  - oncelik:: P0
  - dosyalar:: yol-haritasi/kilometre/FAZ 6 C diski ve fiziksel düzen.md, yol-haritasi/alanlar/Ekosistem/FAZ 6 C diski ve fiziksel düzen 3 — Manifestli, hash doğrulamalı, geri alınabilir.md, docs/TASARIM.md
  - sade:: Disk düzeninin kalan, tarih bekleyen işleri sonraki fazları bir hafta kilitlemesin
  - kanit:: test 175/175 tests (.yolharitasi/testler/eko-dsk-34.txt) · ölçüm: yh sor neden bekliyor EKO-BYN-1a = 'beklemiyor: hazır', yh dogrula 0 hata · dosya: docs/TASARIM.md
- [x] **4b** Taşıma sonrası eski kopyaya bağlı yer imi ve soru kutusu kayıtlarını temizle [id:: eko-dsk-4b] ^eko-dsk-4b
  - ust:: eko-dsk-4
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/yerimi.py,motor/yolharitasi/kutu.py,tests/test_yerimi.py
  - sade:: Eski klasörü gösteren yarım iş satırı ve cevapsız kalmış eski soru listeden düşer
  - kuyruk:: sonra
  - bulundu:: eko-dsk-22
  - oncelik:: P3
  - kanit:: test 2623/2623 (12 atlandı) paket listesi, tests/test_yerimi.py dahil · ruff/mypy temiz
