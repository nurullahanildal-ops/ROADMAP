---
description: Yol haritası — kaldığın yerden sür, önceki çıktıya ekle, işi kanıtla kapat, SONRAKİ ADIM kartını koy
argument-hint: "[boş = devam | ID | proje | proje:ID | alan/kategori | sorular | pano | fikir <not> | <ek not>]"
---

`yh` skill'ini izle. Girdi: `$ARGUMENTS`

- Boşsa = **devam**. Bu sohbette önceki bir yh çıktısı (madde, plan, soru turu, fikir, devir kartı) varsa oradan sürdür: yarım
  adımı bitir, kart "SONRAKİ ADIM" dediyse onu yap; yeni `kaldigimiz_yer` turu açma. Sohbette yh çıktısı yoksa
  `yh sor kaldigimiz_yer` → yarım iş varsa onu sürdür, yoksa imleçteki maddeye `yh basla`.
- Seçim girdisiyse (`<ID>` | `<proje>` | `<proje>:<ID>` | `<alan ya da kategori adı>`; `sorular` `pano` `fikir` önce gelir):
  `yh sec <girdi> --basla` çözer ve seçimi doğrudan yapar (başka projede `--kok` ile o projenin haritasında). Çıkış 3 =
  "seçim yok": metin aşağıdaki gibi önceki çıktıya ektir. `proje belirsiz` derse klasör adıyla yeniden dene.
- Maddeye başlarken `yh kos yurut <ID> --oturum <bu sohbetin modeli>`: `bu sohbet` → burada yap; `alt ajan · model · efor`
  → maddeyi o model + eforla alt ajana ver (istem: `yh goster <ID>` + kos.md "Alt ajan sözleşmesi"), sonucu `yh kos kaydet`.
- `sorular`: `yh sor bekleyen_sorular` → soru turu (seçenekli, önerili; cevap `yh cevap <ID> "…"`).
- `pano`: `yh sor ilerleme` + `yh ac` (Obsidian Roadmap).
- `fikir <not>`: `/yh-fikir <not>` akışı.
- Metin başka bir motor projeyi anıyorsa ("X motoruna …"): `yh proje coz "<metin>"`; `hedef:` çıkarsa iş o motorun
  haritasına gider (skill kural 11), sürücünün haritasına yazılmaz. `yazılmaz` → `/yh-kur` öner, dur. Proje listede
  yoksa `yh proje tara [klasör]`; kişi seçerse `yh proje ekle <yol>`.
- Başka her metin = **önceki çıktıya ek**: bu sohbetteki son yh çıktısına eklenecek not. Önce neye eklediğini tek satırla söyle,
  sonra işle:
  - maddeyi genişletiyorsa: alt madde `yh ekle - "…" --ust <ID>` ya da alan `yh ayarla <ID> <alan> "…" --neden "kişi eki"`;
  - plana aitse: `yh plan <ID>` notuna ekle;
  - fikir kartına aitse (`/yh-fikir` sonrası): kartı güncelle, yerleştiyse yerleşen maddeye uygula;
  - yeni bir işse: `/yh-fikir` akışı; soruysa: `yh sor "<metin>"`.
  Ek belirsizse ya da yapıyı değiştiriyorsa (yeni alan, sıra, kapsam): önce süzgeç (`yh sor --kisiye … --dugum <ID>`), SOR
  gelenleri tek turda sor, cevaptan sonra uygula. Sohbette önceki yh çıktısı yoksa metin `yh sor "<metin>"` olur.

Sonunda `yh devir` çıktısını olduğu gibi cevabın sonuna koy.
