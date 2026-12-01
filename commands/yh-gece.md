---
description: Yol haritası — gece koşusu (takma ad: /yh-kos gece ile aynı)
argument-hint: "[boş = başlat | durum]"
model: sonnet
---

Eski ad; yeni ad `/yh-kos gece`. `yh` skill'ini izle. Girdi: `$ARGUMENTS`. Bu komut kendine yeter; `skills/yh/reference/kos.md`
yalnız hata dalında, yalnız "Durma" bölümü okunur (MOT-VRM-3a).

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur.
- Paralel: `[kos] paralel = N` (N > 1) gece de kendiliğinden okunur; ek bayrak yok.
- Boşsa `yh kos devret --kip gece` çalıştır; çıktıyı (`DEVREDİLDİ …` / `ZATEN SÜRÜYOR …`) tek satır ver. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok. Hata gelirse tek satır ver, `yh devir` çıktısını ekle.
- Sonuna bir satır ekle: "Bundan sonra `/yh-kos gece` yaz."

Push, kurulum, ağ yok (CLAUDE.md §8).
