---
tur: alan
kategori: "[[Motor]]"
kod: MOT-KOS
---
# Plan yürütücü (8. parça)

- [x] **38** yh-kos: biten her maddeye kısa düz açıklama (işçi çıkışı, kos durum, gece raporu) [id:: mot-kos-38] ^mot-kos-38
  - kabul:: işçi bitti satırı düz Türkçe açıklama taşır; yh kos durum ve gece raporu biten maddeleri KOD: açıklama satırıyla verir; test
  - boyut:: S
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/kos.py, skills/yh/reference/kos.md, commands/yh-kos.md, .claude/agents/yh-isci.md, tests/test_kos.py
  - sade:: Koşuda biten her iş için ne yapıldığı ve ne kazandırdığı tek kısa cümleyle gösterilir
  - onay:: kişi 2026-11-28
  - kanit:: test 798/798 OK (yeni 4 test tests/test_kos.py: açıklama ayıklama, durum + gece raporu KOD: açıklama, bitti canlı kaydı kapandı işareti, belge kuralı) / ruff temiz / mypy temiz / dosya: motor/yolharitasi/kos.py, motor/yolharitasi/islem.py, motor/yolharitasi/kanca.py
- [x] **39** Canlı adım notu: sürücü alt ajanın her aracını _durum/CANLI.md'ye yazar (Obsidian), panel hapı adım sayısı + son adım [id:: mot-kos-39] ^mot-kos-39
  - kabul:: madde başında not sıfırlanır; her tool_use bir satır (saat, araç, kısa ayrıntı); son 60 adım; kos_canli.json madde.adim; pano hapı adım sayısı, ipucu son adım (test)
  - efor:: sonnet-medium
  - sade:: Koşu sürerken alt ajanın ne yaptığı Obsidian notunda adım adım görünür; ek token yok.
  - kanit:: test 806/806 OK (test_kos.test_adim_notu_madde_adimlarini_yazar_sinirli_kalir, test_arac_ayrintisi_kisa_parca, test_kos_kuyruk pano); ruff, mypy temiz; kos.py canli_arac+_satir_adimlari+CANLI.md, haritaveri._surucu adim/son, kokpit.js hap
