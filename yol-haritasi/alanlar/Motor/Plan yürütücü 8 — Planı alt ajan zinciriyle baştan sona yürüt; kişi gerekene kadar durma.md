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
