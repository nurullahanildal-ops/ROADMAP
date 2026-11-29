---
tur: fikir
id: F-0025
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-48, mot-kos-48a, mot-kos-48b, mot-kos-48c, mot-kos-49, mot-kos-49a, mot-kos-49b
ilerleme: 7/7
uygulandi: 2026-11-29
---
# F-0025 Koşu sonu hatırlatma: commit'lenmemiş değişiklik ve yolda çıkanlar Türkçe

## Amaç

Her koşu bitince kişi commit'lenmemiş değişiklikleri (hangi işe ait) ve yolda çıkan hata, sorun, soruları Türkçe tek cümleyle görsün

## Kabul

DUR ile biten sahte koşuda gece raporu, `yh kos durum` ve kokpit aynı satırları gösterir; madde başına ve sahipsiz dosya
sayısı `git status` ile tutar; her satır Türkçe tek cümle (sade kuralı). Test ile.

## Boyut gerekçesi

M: veri kaynakları var (madde dosya kaydı, sahipsiz eşleme, olay günlüğü); iş tek özet işlevi, rapora iki bölüm, komut
sonları ve bir kokpit paneli.

## İç tarama

- `yh sor benzer`: benzer madde yok.
- `kos.rapor_yaz()`: biten / kapanmayan / askıda / commit / sorular var; commit'lenmemiş dosya ve koşuda açılan sorun yok.
- Gündüz koşusu (kip kos) commit atmaz (K-0030), değişiklik birikir: bu depoda 78 dosya.
- `kos_yazi.json` + `commit_yollari()` madde başına dosya verir; `beyin.sahipsiz_degisen()`, `haritaveri._commitlenmemis()`.
- `biten_aciklamalari()` (MOT-KOS-38) sade açıklama deseni; kokpit `hatalar()` / `sorunlar()` kutuları koşuya özgü değil.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu (projede var); dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer (3 not); grep commit / push / porcelain / sahipsiz (motor, kokpit, eklenti); rapor_yaz okundu.

## Seçilen yol

Var olan veriyi tek özet işlevinde toplamak; gece raporu, durum çıktısı, komut sonu ve kokpit aynı özeti kullanır.

## Neden hazırı değil

Veri hazır; eksik olan koşu sonunda bunları birleştirip Türkçe göstermek.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Koşu sonu özeti tek kaynak | sade: Koşu bitince kaydedilmemiş değişiklik ve yolda çıkanlar tek yerde toplanır.
  - 1a Özet verisi: commit'lenmemiş dosyalar madde başına ve sahipsiz; koşuda açılan sorun, ret, commit hatası, soru | sade: Hangi dosyanın hangi işe ait olduğu ve yolda ne çıktığı Türkçe cümleyle hazırlanır.
  - 1b Gece raporuna iki bölüm: Commit'lenmemiş değişiklikler ve Yolda çıkanlar, her birinde ne yapmalı satırı | sade: Koşu raporunda kaydedilmemiş işler ve sorunlar ne yapılacağıyla birlikte yazılır.
  - 1c Durum çıktısı, gündüz ve gece komut sonu ve devir kartı bu bölümleri verir | sade: Koşu durunca sohbette de aynı hatırlatma görünür.
- 2 Kokpitte koşu sonu paneli | sade: Kokpitte koşu bitince neyin kaydedilmediğini gösteren panel olur.
  - 2a Pano verisine koşu sonu alanı ve kokpitte Koşu sonu paneli; satır tıkı notu açar | sade: Panelde her satır Türkçe; tıklayınca ilgili iş açılır.
  - 2b Testler: rapor bölümleri, durum çıktısı, panel aynı satırları gösterir | sade: Rapor, sohbet ve panelin aynı şeyi gösterdiği testle denetlenir.

## Etki

`motor/yolharitasi/kos.py`, `haritaveri.py`, `devir.py`; `commands/yh-kos.md`, `commands/yh-gece.md`; `harita/kokpit.js`;
`tests/test_kos.py`, `tests/test_harita_kokpit_tam.py`. Kararlar K-0126, K-0134.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48a|MOT-KOS-48a]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48b|MOT-KOS-48b]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48c|MOT-KOS-48c]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-48|MOT-KOS-48]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49a|MOT-KOS-49a]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49b|MOT-KOS-49b]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-49|MOT-KOS-49]]
<!-- /yh:baglar -->
