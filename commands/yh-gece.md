---
description: Yol haritası — gece koşusu (takma ad: /yh-kos gece ile aynı)
argument-hint: "[boş = başlat | durum]"
model: sonnet
---

Eski ad; yeni ad `/yh-kos gece`. `yh` skill'ini ve `skills/yh/reference/kos.md`'yi izle. Girdi: `$ARGUMENTS`.

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur.
- Boşsa `yh kos devret --kip gece` çalıştır; çıktıyı (`DEVREDİLDİ …` / `ZATEN SÜRÜYOR …`) tek satır ver. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok. Hata gelirse tek satır ver, `yh devir` çıktısını ekle.
- Sonuna bir satır ekle: "Bundan sonra `/yh-kos gece` yaz."

Push, kurulum, ağ yok (CLAUDE.md §8).
