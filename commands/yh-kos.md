---
description: Yol haritası — gündüz koşusu: sürücüyü başlatır, sen yazınca durur (durum = izle)
argument-hint: "[boş = başlat | durum]"
model: sonnet
---

`yh` skill'ini ve `skills/yh/reference/kos.md`'yi izle. Girdi: `$ARGUMENTS`.

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur. `biten KOD: …` satırları son koşuda biten her maddenin
  kısa açıklamasıdır; olduğu gibi madde madde ver.
- Boşsa sürücüyü başlat: `yh kos devret --kip kos`. Kip `kos`: gece dalı yok, limitte durur, kişi yazınca (UserPromptSubmit
  kancası) eldeki madde biter ve koşu durur. Sürücü ayrı süreçtedir; her madde yeni `claude -p` oturumu, bu sohbet kapansa da sürer.
- Çıktı `DEVREDİLDİ …` ya da `ZATEN SÜRÜYOR …` satırı: olduğu gibi tek satır ver. İzleme: `/yh-kos durum`. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok.
- `DUR …` ya da hata gelirse önce `yh kos durum`daki `biten` satırlarını (madde başına tek kısa açıklama), sonra
  bekleyen soruları tek turda ver (`yh sor bekleyen_sorular`), sonra `yh devir` çıktısı olduğu gibi.

Push, kurulum, ağ yok (CLAUDE.md §8); biten her madde kendiliğinden commit'lenir (K-0139), yıkıcı git komutu kancada reddedilir (K-0141). Kişisiz gece koşusu için `/yh-gece`.
