---
description: Yol haritası — koşu: gündüz (sen yazınca durur) ya da gece (limitte bekler, durmaz); durum = izle
argument-hint: "[boş = gündüz | gece | durum | hiz 1|2|3|oto]"
model: sonnet
---

`yh` skill'ini izle. Girdi: `$ARGUMENTS`. Bu komut kendine yeter: `skills/yh/reference/kos.md` yalnız aşağıdaki DUR / hata
dalında ve yalnız ilgili bölümü okunur (MOT-VRM-3a).

- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur. `biten KOD: …` satırları son koşuda biten her maddenin
  kısa açıklamasıdır; olduğu gibi madde madde ver.
- `gece` ise gece dalında başlat: `yh kos devret --kip gece` (`yh/gece-TARİH` dalı, limitte sıfırlanmayı bekler, kişi yazsa da durmaz);
  çıktı kuralları aşağıdakiyle aynı; sabah `/yh-kos durum`, rapor `yol-haritasi/_durum/gece_raporu.md`.
- Boşsa sürücüyü başlat: `yh kos devret --kip kos`. Kip `kos`: gece dalı yok, limitte durur, kişi yazınca (UserPromptSubmit
  kancası) eldeki madde biter ve koşu durur. Sürücü ayrı süreçtedir; her madde yeni `claude -p` oturumu, bu sohbet kapansa da sürer.
- Paralel: `.yolharitasi.toml` içinde `[kos] paralel = N` (N > 1) ya da `"oto"` (varsayılan; tavan `[kos] tavan` = 3) ise sürücü kendiliğinden N işi ayrı iş ağaçlarında aynı anda yürütür; komut aynı, ek bayrak yok. `durum` yuva başına satır verir. Ön izleme: `yh kos plan --paralel N`.
- `hiz 1|2|3|oto` ise yalnız `yh kos hiz <değer>` çalıştır, çıktısını tek satır ver, dur. Değer `[kos] paralel`ın önüne geçer;
  yuvalı koşu sürerken sonraki dolumda geçerli olur (tek ajanla başlamış koşu artışı bir sonraki `devret`te alır). `oto`: motor
  çakışmasız iş sayısına göre 1..tavan seçer (`[kos] tavan`, varsayılan 3). Değersiz `hiz`: şu anki hız.
- Devret, sürücüden önce açık sorunları ve önlemi eksik dersleri kendiliğinden maddeye çevirir, sonra `sira duzenle` çalıştırır;
  çıktıya `hazırlık: …` satırı eklenebilir, onu da olduğu gibi ver.
- Çıktı `DEVREDİLDİ …` ya da `ZATEN SÜRÜYOR …` satırı: olduğu gibi tek satır ver. İzleme: `/yh-kos durum`. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok.
- `DUR …` ya da hata gelirse önce `yh kos durum`daki `biten` satırlarını (madde başına tek kısa açıklama), sonra
  bekleyen soruları tek turda ver (`yh sor bekleyen_sorular`), sonra `yh devir` çıktısı olduğu gibi. Durma nedenini açmak
  gerekiyorsa `reference/kos.md` içinde yalnız "Durma" bölümünü oku (`grep -n` ile bul), bütün dosyayı değil.

Push, kurulum, ağ yok (CLAUDE.md §8); biten her madde kendiliğinden commit'lenir (K-0139), yıkıcı git komutu kancada reddedilir (K-0141). Kişisiz gece koşusu için `/yh-kos gece` (eski ad `/yh-gece` takma ad olarak çalışır).
