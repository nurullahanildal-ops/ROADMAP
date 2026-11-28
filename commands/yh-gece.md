---
description: Yol haritası — gece koşusu: sürücüyü gece dalında başlatır, limitte bekler, kişi yazsa da durmaz (durum = izle)
argument-hint: "[boş = başlat | durum]"
model: sonnet
---

`yh` skill'ini ve `skills/yh/reference/kos.md`'yi izle. Girdi: `$ARGUMENTS`.

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur.
- Boşsa sürücüyü başlat: `yh kos devret --kip gece`. Kip `gece`: `yh/gece-TARİH` dalı açılır, kullanım limitinde sıfırlanmayı
  bekler, kişi yazsa da dur isteğini yok sayar. Sürücü ayrı süreçtedir; her madde yeni `claude -p` oturumu, bu sohbet kapansa da sürer.
- Çıktı `DEVREDİLDİ …` ya da `ZATEN SÜRÜYOR …` satırı: olduğu gibi tek satır ver. İzleme: `/yh-gece durum`. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok.
- Hata gelirse tek satır ver, `yh devir` çıktısını ekle.

Push, kurulum, ağ yok (CLAUDE.md §8); her biten madde gece dalında commit'lenir, yıkıcı git komutu kancada reddedilir (K-0141). Sabah: `yh kos durum`, gece raporu `yol-haritasi/_durum/gece_raporu.md`.
