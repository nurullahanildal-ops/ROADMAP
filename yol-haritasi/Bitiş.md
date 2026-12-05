# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~1 hafta (en iyi ~1 hafta, kötü ~2 hafta).
Güven: orta (3 bitti kaydı, 14 gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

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
  Devralma metodolojisi :a3, 2026-12-05, 1d
  Devralma metodolojisi (2. parça) :a4, 2026-12-05, 1d
  Düzen — her madde yerli yerinde :a5, 2026-12-05, 2d
  Düzen — her madde yerli yerinde (2. parça) :a6, 2026-12-05, 2d
  Ekip kipi — her makine GitHub klonundan bağımsız geliştirici :a7, 2026-12-05, 1d
  Harita (12. parça) :a8, 2026-12-05, 1d
  Plan yürütücü (21. parça) :a9, 2026-12-05, 1d
  Plan yürütücü (23. parça) :a10, after a9, 1d
  Eklenti ve kurulum :a11, 2026-12-05, 1d
```
