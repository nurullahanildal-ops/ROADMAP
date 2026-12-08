# Bitiş

Bugünden son kilometre taşına kalan alanlar. Olası ~6 hafta (en iyi ~4 hafta, kötü ~9 hafta).
Güven: düşük (yalnız 1 bitti kaydı; varsayılan 2 oturum/gün). Varsayım: boyut S / M / L = 1 / 2 / 4 oturum.

**Kilometre taşları:**
- ~~FAZ 0 Keşif ve ana plan~~: 30 / 30 madde · bitti (sıra 1, sıralı)
- FAZ 1 Ortak Git altyapısı: 38 / 39 madde · kalan ~1 gün (sıra 2, sıralı)
- FAZ 2 Laptop katılım kapısı: 5 / 10 madde · kalan ~3 gün (sıra 3)
- ~~FAZ 7 Profesyonel kokpit~~: 21 / 21 madde · bitti (sıra 5)
- v0.1 Özel yetenek reposu: 30 / 35 madde · kalan ~3 gün (sıra 7)
- v1.0 Açık sürüm: 3 / 4 madde · kalan ~1 gün (sıra 8)

```mermaid
gantt
  title Bitiş tahmini
  dateFormat YYYY-MM-DD
  axisFormat %d.%m
  section FAZ 1 Ortak Git altyapısı
  FAZ 1 Ortak Git altyapısı (2. parça) :a0, 2026-12-08, 1d
  section FAZ 2 Laptop katılım kapısı
  FAZ 2 Laptop katılım kapısı :a1, 2026-12-08, 3d
  section FAZ 3 Ortak sözleşmeler ve çekirdek
  FAZ 3 Ortak sözleşmeler ve çekirdek :a2, after a0 a1, 8d
  FAZ 3 Ortak sözleşmeler ve çekirdek (2. parça) :a3, after a0 a1 a2, 2d
  section FAZ 4 Ortak beyin ve beceriler
  FAZ 4 Ortak beyin ve beceriler :a4, after a0 a1 a2 a3, 4d
  section FAZ 5 Bilgi indeksi ve token
  FAZ 5 Bilgi indeksi ve token :a5, after a0 a1 a2 a3, 5d
  section FAZ 6 C diski ve fiziksel düzen
  FAZ 6 C diski ve fiziksel düzen :a6, after a0 a1 a2 a3, 6d
  section FAZ 8 VAREZ tam entegrasyon
  FAZ 8 VAREZ tam entegrasyon :a7, after a0 a1 a2 a3, 4d
  section FAZ 9 Ortak doğrulama ve teslim
  FAZ 9 Ortak doğrulama ve teslim :a8, after a0 a1 a2 a3 a4 a5 a6 a7, 4d
  section v0.1 Özel yetenek reposu
  Herkese açık sürüm (5. parça) :a9, 2026-12-08, 2d
  Herkese açık sürüm (6. parça) :a10, 2026-12-08, 1d
  section v1.0 Açık sürüm
  Herkese açık sürüm :a11, 2026-12-08, 1d
  section Kilometre taşı yok
  Beyin ve devir (3. parça) :a12, after a1, 1d
  Ekip kipi — her makine GitHub klonundan bağımsız geliştirici :a13, after a1, 1d
  Plan yürütücü (23. parça) :a14, 2026-12-08, 1d
  Plan yürütücü (25. parça) :a15, 2026-12-08, 1d
  Plan yürütücü (26. parça) :a16, 2026-12-08, 2d
  Plan yürütücü (27. parça) :a17, 2026-12-08, 1d
```
