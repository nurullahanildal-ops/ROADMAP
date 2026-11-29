---
tur: fikir
id: F-0022
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-41, mot-kos-41a, mot-kos-41b, mot-kos-41c, mot-kos-41d, mot-kos-41e
ilerleme: 6/6
uygulandi: 2026-11-30
---
# F-0022 İkinci ajan: canlı koşu sürerken kişinin verdiği iş

## Amaç

Canlı koşu durmadan ikinci sohbette kişinin seçtiği maddeyi yaptırmak; canlı işle çakışmada uyarı

## Kabul

- `/yh-ikinci KOD` ile verilen iş canlı koşuyu durdurmaz; ikinci işin sahibi oturumun istemleri de dur isteği yazmaz (test).
- İkinci sohbet kendiliğinden iş almaz: canlı koşu sürerken ID'siz `basla` / `sonraki` reddedilir, `/yh-ikinci KOD` yolunu gösterir (test).
- Çakışma (K kararı, 2026-11-28): aynı madde ya da üst / alt madde red; aynı alan, ortak dosya, bağımlılık (`dependsOn`) UYARI satırları, `--onay` olmadan başlamaz (test).
- Sürücü ikinci ajanın maddesine ve onunla çakışan maddeye dokunmaz (`sahiplik.sec` geçer; test).
- Metro haritada seçili maddenin açıklamasında "Ajan başlat" düğmesi: önce denetim, red / uyarı panelde; red değilse terminale `claude "/yh-ikinci KOD"` yazılır, kişi Enter'a basar; uyarıda onay kutusu `--onay` ekler (kokpit testi).
- Standart kitaplık; testler, ruff, mypy temiz.

## Boyut gerekçesi

M: motor komutu + kanca istisnası + ID'siz başlatma reddi + komut / belge + panel düğmesi; çekirdek (paralel `[/]`, çakışma) hazır.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- `sahiplik.py`: oturum başına tek `[/]`; `cakisma` aynı alan / ortak dosyada reddeder; `sec` başka oturumun canlı işini ve onunla çakışanı geçer; `engel` devral kuralı.
- `kos.baska_zincir`: projede tek zincir; ikinci sohbette `kos sonraki` zaten durur.
- `kanca._istek_kos`: kos kipinde canlı sürücü varken herhangi bir istem dur isteği yazar (kişinin ikinci sohbete yazması koşuyu durduruyor).
- `extension.js:eylemKomutu`: "Sürdür" düğmesi komutu terminale yazar, kişi Enter'a basar (1e için desen).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu (projede var olan yapı genişletilir); dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) sahiplik, kos, kanca, kokpit

## Seçilen yol

Var olan sahiplik kurallarını genişletmek: canlı maddeye karşı çakışma raporu, kişi onayıyla aşılabilen alan / dosya engeli, kanca istisnası.

## Neden hazırı değil

Paralel oturum ve çakışma kuralı projede var; eksik olan yalnız kişinin işi vermesi ve uyarı.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 İkinci ajan: canlı koşu sürerken kişinin verdiği iş
  - 1a yh ikinci KOD [--onay]: canlı maddeye karşı çakışma raporu (aynı madde, üst/alt, alan, dosya, dependsOn); red, UYARI ya da onaylıysa bu oturumda basla (test)
  - 1b Kos kancası: /yh-ikinci istemi ve ikinci işin sahibi oturumun istemleri dur isteği yazmaz (test)
  - 1c Canlı koşu sürerken ikinci sohbette ID'siz basla / sonraki reddi; sürücü sec ikinci işi ve çakışanı geçer (test)
  - 1d /yh-ikinci komutu, reference/kos.md ve TASARIM ilgili bölüm
  - 1e Metro haritada seçili madde için Ajan başlat düğmesi: denetim, red / uyarı panelde, terminale claude "/yh-ikinci KOD" (kokpit testi)

## Etki

Kişi canlı koşuyu durdurmadan ikinci işi verir; çakışan iki ajan aynı dosyayı bozmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41a|MOT-KOS-41a]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41b|MOT-KOS-41b]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41c|MOT-KOS-41c]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41d|MOT-KOS-41d]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41e|MOT-KOS-41e]], [[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-41|MOT-KOS-41]]
<!-- /yh:baglar -->
