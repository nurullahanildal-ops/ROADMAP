# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~1 gün (en iyi ~1 gün, kötü ~2 gün).
Güven: orta (90 bitti kaydı, 14 gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section Kilometre taşı yok
  Beyin ve devir :a0, 2026-11-27, 1d
  Bilgi katmanı ve görünüm :a1, 2026-11-27, 1d
  Plan yürütücü :a2, 2026-11-27, 1d
  Sorgu :a3, 2026-11-27, 1d
  Başlangıç hattı :a4, after a3, 1d
  Çekirdek :a5, 2026-11-27, 1d
  Eklenti ve kurulum :a6, 2026-11-27, 1d
  Herkese açık sürüm :a7, after a4, 1d
```
