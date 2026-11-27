---
tur: fikir
id: F-0018
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-37, mot-kos-37a, mot-kos-37b, mot-kos-37c, mot-kos-37d, mot-kos-37e, mot-kos-37f
ilerleme: 7/7
uygulandi: 2026-11-28
---
# F-0018 Claude'a sor düğmeleri: sorun, soru ve hata satırından çözüm üret, istek kuyruğa girer ve koşu çözer

## Amaç

Panelde sorunlar, sorular ve yolda çıkan hatalar kartlarında her satırda Claude'a sor düğmesi olsun (K-0083). Örnek: hatalara düşmüş bir maddeye tıklayıp 'Hata için çözüm üret'e basınca istek kuyruğa yazılır, çalışan koşu onu sıradaki iş olarak alır, sorunu çözer ve kanıtla kapatır; kişi yokken de çözülür; panel isteğin durumunu (kuyrukta, yapılıyor, çözüldü) gösterir

## Kabul

- Sorunlar, sorular ve yolda çıkan hatalar kartlarında her satırda düğme: sorun ve hata için "Çözüm üret", soru için "Öneri üret".
- Düğme `yh iste <tür> <hedef>` çağırır; istek `_durum/istekler/` altına yazılır (sürücü canlıyken de; kuyruk mantığı F-0014).
- Koşu (sohbet ya da gece) isteği sıradaki iş olarak alır: istek ilgili alanda bir madde olur, kaynağı isteği gösterir, sıranın önüne girer.
- Paket isteğin bağlamını taşır: sorun metni, ret nedeni, ilgili ders, hedef madde.
- Sorun / hata isteği maddeyle kanıtla kapanır; sorun da kapanır. Soru isteği cevabı kendisi vermez: öneri seçeneklerini zenginleştirir, karar kişide kalır.
- Panel istek durumunu satırda gösterir: kuyrukta, yapılıyor, çözüldü (kanıt bağlantısı).
- Uçtan uca test: hata satırından istek, sürücü alır, madde kapanır, istek çözüldü, panel durumu.

## Boyut gerekçesi

M: kuyruk (F-0014), sıranın önüne alma (F-0016 35d), panel kartları (F-0015) var ya da yolda. Yeni olan istek kaydı, istekten madde üretme ve düğmeler.

## İç tarama

Basamak 1: parçaların çoğu var.

- `motor/yolharitasi/kuyruk.py`: sürücü canlıyken sohbet yazılarını sıraya alır, madde arasında uygular. İstek kaydı aynı kalıpla yazılır.
- `motor/yolharitasi/kos.py` `sonraki` / `sur`: sıradaki iş seçimi; istek maddesi burada önce gelir.
- `motor/yolharitasi/islem.py` `ekle`: maddeyi alana ekler (istekten madde).
- `motor/yolharitasi/hata.py`, sorunlar, `olaylar.jsonl` `bitti_reddi`: hata ve sorun satırlarının kaynağı.
- `eklenti/yh-harita/extension.js` `onDidReceiveMessage`: webview düğmesi buradan `yh` komutunu çağırır.
- K-0083: düğme kuyruğa yazar, çalışan koşu sıradaki iş olarak alır.

## Dış tarama

Basamak 1'de durdu, dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- `yh sor benzer` "panelde Claude'a sor düğmesi hata satırından çözüm üret istek kuyruğa": yalnız K-0083.
- Kod araması: `kuyruk`, `onDidReceiveMessage`, `bitti_reddi`, `ekle`, `sonraki`.

## Seçilen yol

İstek kaydı ayrı küçük modül (`istek`), kuyrukla aynı kalıp. Koşu madde aralarında bekleyen istekleri maddeye çevirir ve sıranın önüne alır. Düğmeler F-0015 kartlarına eklenir.

Ajan varsayımı (kişi uyurken, soru turu yapılmadı; sabah değiştirilebilir): soru satırındaki düğme cevap vermez, öneri üretir (kişi kapısı korunur). İstek maddesi hedef maddenin alanına düşer; hedef yoksa MOT-KOS.

## Neden hazırı değil

Basamak 1'de durdu: iş bu motorun kuyruk, sıra ve paneline bağlı.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · dependsOn / kilometre / efor -->

alan: MOT-KOS

- 37 Claude'a sor: panel satırından istek, koşu çözer | sade: Paneldeki bir sorun ya da hata tek düğmeyle Claude'a çözdürülür.
  - 37a İstek kaydı: yh iste sorun|soru|hata hedef; _durum/istekler altında durum kuyrukta, yapılıyor, çözüldü | sade: Düğmeye basınca istek kayda girer.
  - 37b Koşu isteği alır: madde arasında istek ilgili alanda madde olur, kaynağı istek, sıranın önüne girer | sade: Çalışan koşu isteği sıradaki iş olarak alır.
  - 37c Paket isteğin bağlamını taşır (sorun metni, ret nedeni, ders); madde kapanınca istek çözüldü ve sorun kapanır | sade: Claude sorunu tüm bağlamıyla görür ve kapatınca istek çözülür.
  - 37d Soru isteği: öneri seçeneklerini zenginleştirir, cevabı kişi verir | sade: Soru için Claude öneri hazırlar, karar kişide kalır.
  - 37e Panel düğmeleri: sorunlar, sorular, yolda çıkan hatalar satırında; eklenti yh iste çağırır; istek durumu satırda | sade: Panelde her satırda düğme ve isteğin durumu görünür.
  - 37f Uçtan uca test: hata satırından istek, sürücü alır, madde kapanır, panel durumu | sade: Bütün döngü tek testte denenir.

## Etki

- Sıra: 37a önce; 37b 37a'ya, 37c 37b'ye, 37d 37a'ya, 37e 37a'ya ve F-0015 kartlarına (MOT-HRT-13e), 37f hepsine bağlı.
- 37b F-0016 35d'nin "sıranın önüne girer" yolunu kullanır; 35d'den sonra.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37a|MOT-KOS-37a]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37b|MOT-KOS-37b]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37c|MOT-KOS-37c]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37d|MOT-KOS-37d]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37e|MOT-KOS-37e]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37f|MOT-KOS-37f]], [[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek#^mot-kos-37|MOT-KOS-37]]
<!-- /yh:baglar -->
