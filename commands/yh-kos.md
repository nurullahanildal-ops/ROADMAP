---
description: Yol haritası — plan yürütücü: maddeleri kişi gerekene kadar yürüt (model aynıysa sohbette, değişirse alt ajan)
argument-hint: "[boş = sıradan sür | durum]"
model: sonnet
---

`yh` skill'ini ve `skills/yh/reference/kos.md`'yi izle. Girdi: `$ARGUMENTS` (`durum` ise yalnız `yh kos durum`).

Döngü (kişi bu komutla alt ajan model + eforunu açıkça istedi). Bu sohbetin modeli = sistem isteminde yazan model
(`opus` | `sonnet` | `haiku`):

0. Taslak ders varsa (`yh ders bekleyen`) önce doldur: `yh ders doldur <ad> --sebep "…" --cozum "…"`. Sebep ve çözümü
   bilmiyorsan dokunma, taslak işaretli kalır; paket de aynı satırı taşır.
1. `yh kos sonraki --oturum <model> --grupla 3`. `DUR …` → 4. `DEVRET …` → `yh kos devret`, çıktısını tek satırla ver ve dur (gece
   sürücüsü ayrı süreçte, her madde yeni oturum; bu sohbet kapansa da sürer).
2. Paket `yürüt: bu sohbet` → maddeyi burada yap (alt ajan yok, token tasarrufu); kos.md "Alt ajan sözleşmesi" aynen geçerli,
   sonucu 5 satır yaz, 3'e geç. `yürüt: alt ajan` → Agent: `subagent_type` `yh-isci` (sözleşme onun sistem isteminde;
   tip yüklü değilse general-purpose + kos.md "Alt ajan sözleşmesi"), `model` ve `effort` paketteki değerler, istem =
   `[ctx:atla]` + paket, başka bir şey değil (context-mode kancası istemi değiştirmez, auto mod tek seferde onaylar; kişi
   yokken zincir takılmaz). Sonucu bekle. Alt ajan başka ajan başlatmaz (yh-isci'de Agent aracı yok).
   Çıktı `GRUP n paket: …` ise `---` ile ayrılmış paketlerin hepsi tek alt ajana gider (aynı model/efor, istem = `[ctx:atla]` +
   tüm gövde); alt ajan her madde için ayrı `yh bitti` verir.
3. `yh kos kaydet <ID> --ozet "<alt ajanın 5 satırı>"`. GRUP ise her ID için ayrı `kos kaydet`. `TAMAM` → 1. `TEKRAR …` → `devam: aynı ajan` ise 2'de yeni ajan açma, aynı alt ajana SendMessage ile devam et; `devam: yeni ajan` ise 2 (yeni model / eforla). `DUR` → 4.
   Her turda kişiye tek satır: `<ID> TAMAM | TEKRAR | DUR`.
4. Dur: bekleyen sorular tek turda (`yh sor bekleyen_sorular`), sonra `yh devir` çıktısı olduğu gibi.

Commit, push, kurulum, ağ yok (CLAUDE.md §8). Alt ajanlı maddede ana sohbete dosya okuma, test çıktısı taşıma; yalnız paket +
sonuç.

Gece boyu kişisiz: terminalde `py -3.12 yh.py kos sur` (yeni `claude -p` oturumu / madde; ayrıntı kos.md "Gece sürücüsü").
