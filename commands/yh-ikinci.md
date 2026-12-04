---
description: Yol haritası — ikinci ajan: canlı koşu sürerken seçtiğin maddeyi bu sohbette yaptırır (koşu durmaz)
argument-hint: "KOD [--onay]"
---

`yh` skill'ini ve `skills/yh/reference/kos.md` "İkinci ajan" bölümünü izle. Girdi: `$ARGUMENTS`.

- Kod yoksa iş alma: tek satır "Hangi madde? `/yh-ikinci KOD`" ver, `yh kos durum` çıktısındaki canlı işi ekle, dur. Bu sohbet
  kendiliğinden iş almaz: ID'siz `yh basla` / `yh kos sonraki` canlı koşu sürerken reddedilir.
- Girdide `--makine AD` varsa: yalnız `yh ikinci KOD --makine AD` çalıştır, çıkan satırı ver, dur. Çıkış 0: maddeye
  `makine:: AD` yazıldı, madde açık kaldı; işi sürücünün yuvası alır (yerel yuva 1 de alabilir). Bu sohbette işe başlama.
  Çıkış 1 `RED: …`: madde ya da makine uygun değil.
- `yh ikinci KOD` (girdide `--onay` varsa ekle) çalıştır:
  - çıkış 1 `RED: …` (madde yok / bitmiş, canlı işin kendisi, üstü ya da altı): satırı olduğu gibi ver, dur.
  - çıkış 2 `UYARI …` (aynı alan, ortak dosya, bağımlılık): satırı ver, kişiye sor: başlasın mı (`/yh-ikinci KOD --onay`) ya da
    beklesin mi. Onaysız başlatma yok.
  - çıkış 0 `[/] KOD …`: madde bu oturumda başladı. `yh kos yurut KOD --oturum <bu sohbetin modeli>`: `bu sohbet` → burada yap;
    `alt ajan · model · efor` → o model + eforla alt ajana ver (istem: `yh goster KOD` + kos.md "Alt ajan sözleşmesi").
    Kanıtla kapat: `yh bitti KOD --kanit "…"`.
- Canlı koşuya dokunma: `yh kos sonraki` / `devret` / `dur` yok; sürücü bu maddeye ve onunla çakışana dokunmaz. Bu sohbetteki
  istemler koşuyu durdurmaz.

Sonunda `yh devir` çıktısını olduğu gibi koy. Push, kurulum, ağ yok (CLAUDE.md §8); yıkıcı git komutu kancada reddedilir (K-0141).
