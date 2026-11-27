---
tur: fikir
id: F-0016
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-34, mot-kos-34a, mot-kos-34b, mot-kos-34c, mot-kos-35, mot-kos-35a, mot-kos-35b, mot-kos-35c, mot-kos-35d, mot-kos-35e, mot-kos-35f
ilerleme: 11/11
uygulandi: 2026-11-28
---
# F-0016 Soruları önceden cevapla: sıradaki işlerin kişi kapıları ve olası soruları panelde toplu cevaplanır, koşu bölünmez

## Amaç

Koşu kişi kapısında durup bölünmesin. Kişi panelde sıradaki işlerin kişi kapılarını ve olası sorularını sırası gelmeden görür, biriken sorularla birlikte tek seferde cevaplar; sırası gelince süzgeç ön cevabı bulur, soru tekrar sorulmaz, madde beklemeye düşmez. Cevaptan sonra madde değiştiyse ön cevap bayat sayılır, yeniden sorulur

Kapsam büyütme (2026-11-27): koşu soru ya da kişi kapısı yüzünden durmaz; o madde ve ona bağlı maddeler atlanır, koşu diğer işlerle sürer. Soru panelin Sorular kısmına öneri cevaplarla kaydedilir. Kişi cevaplayınca madde ve atlanan bağlıları akışın önüne girer, döngü sürer.

## Kabul

- Sohbet koşusu (`/yh-kos`) ve gece sürücüsü soruda ya da kişi kapısında durmaz; hazır başka madde varsa sürer.
- Soru açılan maddenin bağlıları (bağımlılık, alt maddeler) atlanır; panel her sorunun altında atlanan maddeleri gösterir.
- Her kişi sorusu panelde en az 2 seçenek ve öneriyle durur (işçi sorusu da kapı sorusu da).
- Cevaptan sonra madde `[ ]` olur ve sıranın önüne girer; bağlıları ardından açılır.
- Hazır iş bitince iki koşu da durur (bekleme yok); DUR metni bekleyen soru ve atlanan madde sayısını verir.
- Sıradaki işlerin kişi kapıları panelde sırası gelmeden cevaplanabilir; ön cevap süzgeçte bulunur; madde sonradan değişirse ön cevap bayat sayılır.
- Uçtan uca test: soru, atla, başka madde biter, cevap, öne girer, bağlı açılır.

## Boyut gerekçesi

M'den L'ye büyüdü: iki dal (önceden cevaplama + atla, sür, geri ekle). Parçaların çoğu var (kos, sira, süzgeç, panel); iş onları bağlamak ve sohbet koşusunu sürücüyle aynı davranışa getirmek. Kişi cevabı: L, tek fikir.

## İç tarama

Basamak 1: projede büyük kısmı var, genişletilir.

- `motor/yolharitasi/kos.py` `askiya_al`: gözetimsiz kipte kişi kapılı hazır maddeyi `[?]` yapar. Eksik: bir `[/]` yaprak varken hiç çalışmaz; soruya seçenek / öneri yazmaz.
- `kos.py` `sur` (MOT-KOS-19): madde `[?]` olunca zincir sürer. Sohbet döngüsü (`commands/yh-kos.md` 3. adım) ise `kaydet` soru DUR'unda durur; `sonraki` gözetimsiz çağrılmaz, kapıda DUR verir.
- `motor/yolharitasi/sira.py` `bekleme_nedeni`: üstü `[?]` ya da bağımlılığı bitmemiş madde sıraya girmez (bağlı atlama hazır). `acar`: önü açılacak madde sayısı.
- `yh cevap` (`cli.py`): karar notu yazar, madde `[?]` olur `[ ]`.
- `motor/yolharitasi/suzgec.py`: `--secenek` / `--oneri` maddeye `secenek::` / `oneri::` yazar.
- `motor/yolharitasi/haritaveri.py` pano: Sorular soru, seçenek ve öneri gösterir; atlanan bağlıları göstermez.
- `yh sor benzer` iki aramada benzer kayıt bulmadı. Komşu: F-0017 (`/yh-kos` sürücüyü başlatır).

## Dış tarama

Basamak 1'de durdu; dış tarama gerekmez (projede var).

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer` "soru yüzünden durunca madde ve bağlıları atlanır, koşu sürer, cevaplanınca geri eklenir": yok.
- `yh sor benzer` "panel sorular öneri cevap, cevaplanınca bekleyen madde sıraya döner": yok.
- Kod araması: `gozetimsiz`, `askiya_al`, `bekleme_nedeni`, `secenek`, `oneri`, `MOT-KOS-19`.

## Seçilen yol

Var olanı genişlet: sohbet koşusu sürücünün atla-sür davranışını alır; `askiya_al` yalnız yürüyen maddeyi korur, kapı sorusuna varsayılan seçenek ve öneri yazar; işçi sorusu seçenek ve öneri taşır; panel atlanan bağlıları gösterir; taze cevaplı madde sıranın önüne girer. Kişi cevapları: hazır iş bitince ikisi de durur; cevaplanan sıranın önüne; boyut L.

## Neden hazırı değil

Basamak 1'de durdu: iş bu motorun kendi sıra / süzgeç / panel yapısına bağlı, dış araç gerekmez.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: MOT-KOS

- 1 Önceden cevaplama: sıradaki işlerin kişi kapıları panelde sırası gelmeden cevaplanır
  - 1a Panel Sorular sıradaki işlerin kişi kapılarını ve olası sorularını öneri cevaplı listeler | sade: Sırası gelmemiş işlerin soruları da panelde görünür.
  - 1b Ön cevap süzgece yazılır; sırası gelince süzgeç CEVAP verir, madde beklemeye düşmez | sade: Önceden verilen cevap sırası gelince kullanılır.
  - 1c Cevaptan sonra madde değiştiyse ön cevap bayat sayılır, yeniden sorulur | sade: Madde değişirse eski cevap yeniden sorulur.
- 2 Soruda atla, sür, cevapla geri ekle
  - 2a Sohbet koşusu soruda ve kişi kapısında durmaz; askiya_al yalnız yürüyen maddeyi korur | sade: Koşu soru gelince durmaz, başka işe geçer.
  - 2b Kişi sorusu en az 2 seçenek ve öneri taşır (işçi sorusu, kapı sorusu) | sade: Her soru panelde önerilen cevapla durur.
  - 2c Panel Sorular her sorunun altında atlanan bağlı maddeleri gösterir | sade: Panel hangi işlerin bu soruyu beklediğini gösterir.
  - 2d Cevaplanan madde ve bağlıları sıranın önüne girer | sade: Cevaplanan iş sıranın başına geçer.
  - 2e Hazır iş bitince sürücü ve sohbet koşusu durur; DUR metni bekleyen soru ve atlanan madde sayısını verir | sade: İş kalmayınca koşu durur ve kaç sorunun beklediğini söyler.
  - 2f Uçtan uca test: soru, atla, başka madde biter, cevap, öne girer, bağlı açılır | sade: Bütün döngü tek testte denenir.

## Etki

- Sıra: 2a önce; 2d 2a'ya, 2e 2d'ye, 2f bütün 2 dalına bağlı.
- F-0017 `/yh-kos`'u sürücü başlatıcıya çevirirse 2a'nın sohbet döngüsü kısmı sürücüye düşer; 2a yerleşirken F-0017 ile birlikte bakılır.
- Kararlar (konu fikir): hazır iş bitince ikisi de durur; cevaplanan sıranın önüne; boyut L.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-34a|MOT-KOS-34a]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-34b|MOT-KOS-34b]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-34c|MOT-KOS-34c]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-34|MOT-KOS-34]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35a|MOT-KOS-35a]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35b|MOT-KOS-35b]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35c|MOT-KOS-35c]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35d|MOT-KOS-35d]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35e|MOT-KOS-35e]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35f|MOT-KOS-35f]], [[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-35|MOT-KOS-35]]
<!-- /yh:baglar -->
