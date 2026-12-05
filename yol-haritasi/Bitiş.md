# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~2 hafta (en iyi ~2 hafta, kötü ~3 hafta).
Güven: düşük (yalnız 2 bitti kaydı; varsayılan 2 oturum/gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

**Kilometre taşları:**
- v0.1 Özel yetenek reposu: 30 / 34 madde · kalan ~2 gün (sıra 1, sıralı)
- v1.0 Açık sürüm: 3 / 4 madde · kalan ~1 gün (sıra 2, sıralı)

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section v0.1 Özel yetenek reposu
  Herkese açık sürüm (5. parça) :a0, 2026-12-05, 2d
  section v1.0 Açık sürüm
  Herkese açık sürüm :a1, after a0, 1d
  section Kilometre taşı yok
  Başlangıç hattı (20. parça) :a2, 2026-12-05, 1d
  Başlangıç hattı (21. parça) :a3, 2026-12-05, 1d
  Devralma metodolojisi :a4, 2026-12-05, 1d
  Devralma metodolojisi (2. parça) :a5, 2026-12-05, 1d
  Düzen — her madde yerli yerinde :a6, 2026-12-05, 3d
  Düzen — her madde yerli yerinde (2. parça) :a7, 2026-12-05, 3d
  Ekip kipi — her makine GitHub klonundan bağımsız geliştirici :a8, 2026-12-05, 2d
  Harita (12. parça) :a9, 2026-12-05, 1d
  Plan yürütücü (21. parça) :a10, 2026-12-05, 1d
  Plan yürütücü (23. parça) :a11, after a10, 2d
  Eklenti ve kurulum :a12, 2026-12-05, 1d
```
