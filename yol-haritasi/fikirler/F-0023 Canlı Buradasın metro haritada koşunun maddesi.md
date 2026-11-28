---
tur: fikir
id: F-0023
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: S
merdiven: 1
dogrulandi: evet
maddeler: mot-hrt-30, mot-hrt-30a, mot-hrt-30b
ilerleme: 3/3
uygulandi: 2026-11-28
---
# F-0023 Canlı Buradasın: metro haritada koşunun maddesi

## Amaç

Canlı koşu sürerken Buradasın rozeti koşunun o an yaptığı maddeyi ana dal › dal › madde düzeyinde göstersin

## Kabul

- Koşu canlıyken metro, yol ve hat görünümünde Buradasın canlı maddeye (`canlidurum.kod`) gider; alt maddeyse üst maddesi işaretli (kokpit testi).
- Metro ağacının varsayılan açılışı canlı maddenin ana dalına ve dalına iner; kişinin seçimi korunur (kokpit testi).
- Canlı durum değişince rozet yeniden çizilir (harita.json beklenmez).
- Koşu yoksa bugünkü davranış: `pano.simdi` (test).

## Boyut gerekçesi

S: tek yardımcı fonksiyon + üç görünümde kullanım + yeniden çizim tetiği; veri (`canliDurum`) eklentide hazır.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- `kokpit.js` metro / yol / hat görünümleri Buradasın'ı `pano.simdi.kod`'dan alıyor (canlı maddeye bakmıyor).
- `extension.js:canliDurum` canlı madde kodunu `kos_canli.json`'dan verir; `harita.html` `canlidurum` mesajında `canliD`'yi tutar, yalnız bandı çizer.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu; dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) Buradasın, canliDurum, pano.simdi

## Seçilen yol

Var olan canlı veriyi Buradasın'a bağlamak.

## Neden hazırı değil

Veri ve rozet projede var; yalnız kaynak yanlış.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Canlı Buradasın: metro haritada koşunun maddesi
  - 1a kokpit.js: tek buradaKod(v, canliD) yardımcısı; canlıysa canlı madde, değilse pano.simdi; metro, yol, hat aynı kaynağı kullanır (kokpit testi)
  - 1b harita.html: canlidurum gelince görünüm yeniden çizilir, seçim korunur; metro varsayılan açılışı canlı dala iner (kokpit testi)

## Etki

Kişi haritaya bakınca koşunun o an nerede olduğunu görür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-30a|MOT-HRT-30a]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-30b|MOT-HRT-30b]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-30|MOT-HRT-30]]
<!-- /yh:baglar -->
