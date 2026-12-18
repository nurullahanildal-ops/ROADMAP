---
description: Yol haritası — koşu: tek komut, sen durdurana kadar sürer (dur = durdur, durum = izle)
argument-hint: "[boş = başlat | dur | durum | hiz 1|2|3|oto]"
model: sonnet
---

`yh` skill'ini izle. Girdi: `$ARGUMENTS`. Bu komut kendine yeter: `skills/yh/reference/kos.md` yalnız aşağıdaki DUR / hata
dalında ve yalnız ilgili bölümü okunur (MOT-VRM-3a).

- Soru (F-0084): vekil açıksa iç soruyu kişiye götürme; yalnız süzgecin `SOR` dediği kritik soruyu düz dille ver.
- Boşsa (ya da eski ad `gece`) sürücüyü başlat: `yh kos devret --kip gece` (MOT-KOS-128). Tek kip vardır: koşu kişi
  durdurana kadar sürer. Sohbete yazmak durdurmaz; limitte sıfırlanmayı bekler (önce öbür hesaba geçer); soru, sorgu ya da
  hazır iş yokken kapanmaz, 5 dk'da bir yeniden bakar (`kos durum`: "bekliyor (…)"). Yalnız `dur` ve sert hata (git ihlali,
  duraklatma, bulunamayan madde) durdurur. Her seçimden sonra eski yh kurulumu (`kur_kullanici --guncelle`) bu makinenin
  hesaplarında kendiliğinden tazelenir; ekip kipinde öbür makinenin sürücüsü de aynısını yapar. Ekip projesinde iş ana dalda
  yürür; ekip dışında `yh/gece-TARİH` dalında. Sürücü ayrı süreçtedir; her madde ortak `yh_ajan` motoruyla (`[kos] motor = oto | claude | gemini | codex | opencode`, varsayılan sıra `claude → gemini → codex → opencode`, kota/erişim hatasında otomatik geçiş, `yh ajan yokla|durum`) yürütülür, bu sohbet kapansa da sürer.
- `dur` ise yalnız `yh kos dur --kisi` çalıştır, çıktısını tek satır ver, dur: eldeki madde biter, yenisi başlamaz.
- `durum` ise yalnız `yh kos durum` çalıştır, çıktısını ver, dur. `biten KOD: …` satırları son koşuda biten her maddenin
  kısa açıklamasıdır; olduğu gibi madde madde ver.
- `hiz 1|2|3|oto` ise yalnız `yh kos hiz <değer>` çalıştır, çıktısını tek satır ver, dur. Değer `[kos] paralel`ın önüne geçer;
  yuvalı koşu sürerken sonraki dolumda geçerli olur. `oto`: motor çakışmasız iş sayısına göre 1..tavan seçer (`[kos] tavan`,
  varsayılan 3). Değersiz `hiz`: şu anki hız.
- Paralel: `.yolharitasi.toml` içinde `[kos] paralel = N` (N > 1) ya da `"oto"` ise sürücü N işi ayrı iş ağaçlarında aynı anda
  yürütür; komut aynı. Ön izleme: `yh kos plan --paralel N`.
- Devret, sürücüden önce açık sorunları ve önlemi eksik dersleri kendiliğinden maddeye çevirir, sonra `sira duzenle` çalıştırır;
  çıktıya `hazırlık: …` satırı eklenebilir, onu da olduğu gibi ver.
- Çıktı `DEVREDİLDİ …` ya da `ZATEN SÜRÜYOR …` satırı: olduğu gibi tek satır ver. İzleme: `/yh-kos durum`. Maddeleri bu sohbette
  yürütme, paket okuma, alt ajan açma yok.
- `DUR …` ya da hata gelirse önce `yh kos durum`daki `biten` satırlarını (madde başına tek kısa açıklama), sonra
  bekleyen soruları tek turda ver (`yh sor bekleyen_sorular`), sonra `yh devir` çıktısı olduğu gibi. Durma nedenini açmak
  gerekiyorsa `reference/kos.md` içinde yalnız "Durma" bölümünü oku (`grep -n` ile bul), bütün dosyayı değil.

Biten her madde kendiliğinden commit'lenir (K-0139); ekip kipinde ana makine iter. Yıkıcı git komutu kancada reddedilir (K-0141).
