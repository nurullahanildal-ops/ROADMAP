# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~1 gün (en iyi ~1 gün, kötü ~2 gün).
Güven: orta (365 bitti kaydı, 14 gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

**Kilometre taşları:**
- ~~v0.1 Özel yetenek reposu~~: 28 / 28 madde · bitti (sıra 1, sıralı)
- v1.0 Açık sürüm: 2 / 4 madde · kalan ~1 gün (sıra 2, sıralı)

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section v1.0 Açık sürüm
  Herkese açık sürüm :a0, 2026-11-29, 1d
  Herkese açık sürüm (4. parça) :a1, 2026-11-29, 1d
  section Kilometre taşı yok
  Başlangıç hattı (5. parça) :a2, 2026-11-29, 1d
  Harita (7. parça) :a3, 2026-11-29, 1d
  Harita (8. parça) :a4, 2026-11-29, 1d
  Harita (10. parça) :a5, 2026-11-29, 1d
  Plan yürütücü (1. parça) :a6, 2026-11-29, 1d
  Plan yürütücü (8. parça) :a7, 2026-11-29, 1d
  Harita (9. parça) :a8, after a7, 1d
  Başlangıç hattı (6. parça) :a9, after a7 a8, 1d
  Plan yürütücü (9. parça) :a10, after a6, 1d
  Sorgu :a11, 2026-11-29, 1d
  Çekirdek (2. parça) :a12, 2026-11-29, 1d
  Başlangıç hattı (7. parça) :a13, after a12, 1d
  Başlangıç hattı (8. parça) :a14, after a12, 1d
  Eklenti ve kurulum (2. parça) :a15, 2026-11-29, 1d
```
