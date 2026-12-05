---
tur: fikir
id: F-0065
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
merdiven: 1
boyut: S
oncelik: hemen
dogrulandi: evet
maddeler: mot-hrt-47, mot-hrt-47a, mot-hrt-47b
ilerleme: 3/3
uygulandi: 2026-12-05
---
# F-0065 Soru cevabı panelde tek basışta gitsin

## Amaç

Koşu sürerken soru kartındaki cevap tek tıkta gider; kart geri gelmez, yazılan metin ve düğme durumu yeniden çizimde korunur

## Kabul

- Koşu sürerken (harita.json sık yazılırken) soru kartındaki seçenek ya da Gönder tek tıkta gider; `yh cevap` bir kez çalışır.
- Cevaplanan kart, yeni veri onu listeden çıkarana (ya da 60 sn) kadar yeniden çizilmez.
- Yazılan "Diğer" metni, açık kart ve "gönderiliyor…" durumu yeniden çizimde korunur.
- Node testi önce kırmızı (hata yeniden üretilir), sonra yeşil.

## Boyut gerekçesi

S: iki dosya (harita/harita.html, eklenti/yh-harita/extension.js) + bir test.

## İç tarama

- `ciz()` her yeni harita.json'da bütün `#kok` alanını yeniden yazar (harita/harita.html:513); koşuda harita.json sık yenilenir (otoYenileci, .git/logs/HEAD izleyici, kos yazımları).
- Düğme durumu (disabled, `gidiyor`, `.cevapdurum` "gönderiliyor…") yalnız DOM'da; yeniden çizimde kaybolur, kart yeniden etkin görünür. `yaziAl` / `yaziKoy` yalnız metni ve açık kartı korur (harita.html:447-462).
- Tık mousedown ile mouseup arasında yeniden çizim olursa olay hiç oluşmaz (düğme yer değiştirir).
- Cevap sonrası `yenileGonder` önce bayat harita.json'u yollar, sonra `uret` (extension.js:948, 1037); bayat veri kartı geri getirebilir.
- Hipotez; 1a testi ile doğrulanır. Olay günlüğünde saniyeler içinde yinelenen `cevap` olayı yok: basışlar motora ulaşmadan kayboluyor.

## Dış tarama

Dış depo gerekmez: iç kodda kökü ve hazır parçalar var (iç tarama). Ağ taraması yapılmadı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- yh sor benzer: 'soru cevap yanıt düğmesi sayfa yenileniyor' → yok; kod: harita.html ciz / cevap tık işleyicisi, extension.js cevap yolu; olaylar.jsonl yinelenen cevap sayımı

## Seçilen yol

kendimiz: istemcide gönderilen kodlar kümesi, işaretçi basılıyken çizim erteleme, cevap yolunda tek gönderim.

## Neden hazırı değil

Panelin kendi çizim döngüsü hatası.

## Lisans

Kod alınmıyor.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-HRT

- 1 Cevap tek basışta | dosyalar: harita/harita.html, eklenti/yh-harita/extension.js, tests/test_harita_cevap_tek_basis.py
  - 1a Yeniden üret | sade: node testi mesaj dizisi: soru kartı çizilir → cevap tıkı → araya aynı soruyu içeren yeni veri → cevapsonuc → yeni veri; kart ve düğme durumu beklenen değil (kırmızı); gerçek panelde de bir kez denenir
  - 1b Düzelt | sade: `gonderilen` kümesi (kod → zaman) kartı veri onaylayana ya da 60 sn'ye kadar gizler ve düğmeyi `gidiyor` tutar; işaretçi basılıyken `ciz` pointerup'a ertelenir; cevap yolunda bayat `gonder()` kalkar, `uret` sonrası tek gönderim | sonra: 1a

## Etki

Kişi soruya bir kez cevap verir; koşu cevabı hemen alır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-47a|MOT-HRT-47a]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-47b|MOT-HRT-47b]], [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-47|MOT-HRT-47]]
<!-- /yh:baglar -->
