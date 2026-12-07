---
description: Yol haritası — eski ad; koşu artık tek komut: /yh-kos (takma ad)
argument-hint: "[boş = başlat | durum]"
model: sonnet
---

Eski ad; yeni ad `/yh-kos` (MOT-KOS-128c: tek kip, sen durdurana kadar sürer). `yh` skill'ini izle. Girdi: `$ARGUMENTS`.
Bu komut kendine yeter; `skills/yh/reference/kos.md` yalnız hata dalında, yalnız "Durma" bölümü okunur (MOT-VRM-3a).

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur.
- Boşsa `yh kos devret --kip gece` çalıştır; çıktıyı (`DEVREDİLDİ …` / `ZATEN SÜRÜYOR …`) tek satır ver. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok. Hata gelirse tek satır ver, `yh devir` çıktısını ekle.
- Sonuna bir satır ekle: "Bundan sonra `/yh-kos` yaz; durdurmak için `/yh-kos dur`."
