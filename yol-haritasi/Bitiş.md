# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~1 gün (en iyi ~1 gün, kötü ~1 gün).
Güven: orta (506 bitti kaydı, 14 gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

**Kilometre taşları:**
- v0.1 Özel yetenek reposu: 28 / 30 madde · kalan ~1 gün (sıra 1, sıralı)
- v1.0 Açık sürüm: 3 / 4 madde · kalan ~1 gün (sıra 2, sıralı)

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section v0.1 Özel yetenek reposu
  Herkese açık sürüm (5. parça) :a0, 2026-11-30, 1d
  section v1.0 Açık sürüm
  Herkese açık sürüm :a1, after a0, 1d
  section Kilometre taşı yok
  Başlangıç hattı (5. parça) :a2, 2026-11-30, 1d
  Başlangıç hattı (9. parça) :a3, 2026-11-30, 1d
  Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı :a4, 2026-11-30, 1d
  Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (2. parça) :a5, 2026-11-30, 1d
  Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (3. parça) :a6, after a5, 1d
  Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (4. parça) :a7, 2026-11-30, 1d
```
