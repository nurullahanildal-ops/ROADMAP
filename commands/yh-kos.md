---
description: Yol haritası — plan yürütücü: maddeleri alt ajan zinciriyle kişi gerekene kadar yürüt
argument-hint: "[boş = sıradan sür | durum]"
---

`yh` skill'ini ve `skills/yh/reference/kos.md`'yi izle. Girdi: `$ARGUMENTS` (`durum` ise yalnız `yh kos durum`).

Döngü (kişi bu komutla alt ajan model + eforunu açıkça istedi):

1. `yh kos sonraki`. `DUR …` gelirse 4'e geç.
2. Agent: `subagent_type` general-purpose, `model` ve `effort` paketteki değerler, istem = paket + kos.md "Alt ajan
   sözleşmesi" bölümü; istemin ilk satırı `[ctx:atla]` (context-mode kancası istemi değiştirmez, auto mod tek seferde
   onaylar; kişi yokken zincir takılmaz). Sonucu bekle. Alt ajan başka ajan başlatmaz.
3. `yh kos kaydet <ID> --ozet "<alt ajanın 5 satırı>"`. `TAMAM` → 1. `TEKRAR …` → 2 (yeni model / eforla). `DUR` → 4.
   Her turda kişiye tek satır: `<ID> TAMAM | TEKRAR | DUR`.
4. Dur: bekleyen sorular tek turda (`yh sor bekleyen_sorular`), sonra `yh devir` çıktısı olduğu gibi. Bağlam eşiği ise kişi
   `/clear` + `/yh-kos` yazar; zincir kaldığı yerden sürer.

Commit, push, kurulum, ağ yok (CLAUDE.md §8). Ana sohbete dosya okuma, test çıktısı taşıma; yalnız paket + sonuç.

Gece boyu kişisiz: terminalde `py -3.12 yh.py kos sur` (yeni `claude -p` oturumu / madde; ayrıntı kos.md "Gece sürücüsü").
