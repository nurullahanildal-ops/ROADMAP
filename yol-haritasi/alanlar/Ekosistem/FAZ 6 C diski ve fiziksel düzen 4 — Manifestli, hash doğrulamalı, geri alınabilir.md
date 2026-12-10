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
- [!] **33** C kökü karantinasını kesin sil (2026-12-17 sonrası, ayrı onay) [id:: eko-dsk-33] ^eko-dsk-33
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
