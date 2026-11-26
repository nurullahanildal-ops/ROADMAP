# Plan yürütücü (`yh kos`, `/yh-kos`, F-0003)

İnce orkestratör sohbet + her madde için taze bağlamlı alt ajan. Motor ne yapılacağını söyler (`yh kos sonraki`) ve sonucu
doğrular (`yh kos kaydet`); işi alt ajan yapar. Kişi gerekene kadar durmaz (K-0014).

## Giriş: deney sonucu (MOT-KOS-1a, 2026-11-26)

| deney | sonuç |
|---|---|
| Agent `model: haiku`, `effort: low` | alt ajan `claude-haiku-5-5` bildirdi: model uygulanıyor |
| Agent `model: sonnet`, `effort: medium` | alt ajan `claude-sonnet-5-5` bildirdi: model uygulanıyor |
| efor alt ajanda görünüyor mu | ikisi de "istemde efor yazmıyor": içeriden doğrulanamaz; parametre kabul edildi, etkisi ölçülemedi |
| alt ajan iç içe ajan çağırıyor mu | Agent aracı var. context-mode kancası çağrı girdisini değiştirdiği için auto mod ilk çağrıyı onaylamıyor; aynı girdiyle ikinci çağrı geçti (sonnet), haiku yeniden denemedi |

Sonuç: zincir tek düzey kurulur. Orkestratör alt ajanı başlatır; alt ajan başka ajan başlatmaz (kanca + auto mod engeli,
ayrıca bağlam ölçümü bozulur). Model paketten kesin uygulanır; efor "en iyi çaba" sayılır.

## Döngü (orkestratör)

1. `yh kos sonraki` → `DUR <neden>` ise dur (aşağıda). Değilse paket: ID, model, efor, görev, dosyalar, doğrulama, dersler.
2. Agent: `model` = paketteki model, `effort` = paketteki efor (kişi `/yh-kos` yazdı: açık istek), `subagent_type`
   general-purpose, istem = `[ctx:atla]` + paketin tamamı + aşağıdaki sözleşme. Ön planda bekle (sonuç gerekir).
   `[ctx:atla]`: context-mode kancası Agent istemini değiştirince auto mod onayı düşer (kişi yokken zincir durur); yerel
   eklenti yaması bu işaretle istemi olduğu gibi bırakır (MOT-KOS-8).
3. Alt ajanın ≤ 5 satırlık sonucu → `yh kos kaydet <ID> --ozet "<sonuç>"`. `TAMAM` → 1. `TEKRAR` → aynı madde bir kez daha
   (efor +1). `DUR` → dur.
4. Ana sohbete yalnız paket + 5 satır girer; dosya okuma, test çıktısı alt ajanda kalır.

## Durma

`kisi::`, §8 onayı, korunan yol, kişi kategorisi, plan / dal / kod kapısı, süzgeçten SOR (`[?]`), ikinci başarısız deneme,
sırada hazır madde yok, ya da bağlam ≥ `[kos] baglam_esigi` (varsayılan %70, `baglam.json`). Durunca:
bekleyen sorular tek turda (`yh sor bekleyen_sorular`), sonra `yh devir` kartı olduğu gibi. Kişi cevaplayınca `/yh-kos` kaldığı
yerden sürer.

## Alt ajan sözleşmesi

- Giriş: paket. Bütün planı okuma; gerekirse yalnız `yh goster <ID>` / `yh kaynak <ID>`.
- İş: maddeyi yap, testini yaz / çalıştır (`[tarif]` komutları), kanıtla kapat:
  `yh bitti <ID> --kanit "test N/N … / ölçüm … / dosya: …"`. Kanıt uydurulmaz; kapanmıyorsa kapatma, nedenini yaz.
- Yasak: commit, push, ağ, paket kurulumu, korunan yollar (`CLAUDE.md`, `.claude/`), maddenin dosyaları dışına yazma
  (yeni test dosyası serbest), başka ajan başlatma, kişiye soru (soru gerekiyorsa `yh sor --kisiye … --dugum <ID>` ve dur).
- Yeni iş bulunursa `yh ekle <alan> "başlık" --bulundu <ID>`.
- Çıkış en çok 5 satır: `durum: bitti | kapanmadı | soru`, değişen dosyalar, kanıt, varsa bulunan iş / engel.
