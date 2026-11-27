# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~1 gün (en iyi ~1 gün, kötü ~1 gün).
Güven: orta (231 bitti kaydı, 14 gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section Kilometre taşı yok
  Başlangıç hattı (4. parça) :a0, 2026-11-27, 1d
  Beyin ve devir (2. parça) :a1, 2026-11-27, 1d
  Harita :a2, 2026-11-27, 1d
  Harita (2. parça) :a3, after a2, 1d
  Plan yürütücü (5. parça) :a4, 2026-11-27, 1d
  Herkese açık sürüm :a5, after a3, 1d
```
