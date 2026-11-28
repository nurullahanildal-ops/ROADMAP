---
tur: fikir
id: F-0024
durum: yerlesti
kaynak: kisi
tarih: 2026-11-28
boyut: S
merdiven: 1
dogrulandi: evet
maddeler: mot-hrt-31, mot-hrt-31a, mot-hrt-31b
ilerleme: 3/3
uygulandi: 2026-11-28
---
# F-0024 Canlı koşu kartında Durdur düğmesi

## Amaç

Canlı koşu kartındaki düğme aktif koşuyu eldeki madde bitince durdursun; sonraki maddeye geçmesin, eldeki maddeyi yarıda kesmesin

## Kabul

- Kokpit ve kenar kokpit canlı bandında "Durdur" düğmesi; basınca `yh kos dur --kisi` çalışır, yalnız dur işareti yazar (kokpit testi).
- Düğme "Durduruluyor: madde bitince" olur; koşu durunca kaybolur.
- Eldeki madde yarıda kesilmez, sonraki maddeye geçilmez: sürücü işarete yalnız madde arasında bakar (test).
- Düğme isteği gece kipinde de geçerli (kişi açıkça bastı); kancanın yazdığı dur isteği gece kipinde bugünkü gibi yok sayılır (test).

## Boyut gerekçesi

S: motorda bir bayrak + panelde düğme ve mesaj; `yh kos dur` hazır.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- `kos.dur_iste` / `kos_dur_istegi` işareti ve `yh kos dur` var; sürücü madde arasında bakar, gece kipi yok sayar.
- `extension.js` canlı bant (`kenarCanli`, `canliDurum`) ve `kokpit.js:canliBantHtml` düğmenin yeri.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu; dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) dur_iste, kos dur, canlı bant

## Seçilen yol

Var olan dur isteğine panelden bir düğme bağlamak.

## Neden hazırı değil

Motor tarafı hazır; eksik olan düğme ve gece kipinde kişi isteği.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Canlı koşu kartında Durdur düğmesi
  - 1a Motor: yh kos dur --kisi gece kipinde de durdurur; sürücü işarete yalnız madde arasında bakar, eldeki madde kesilmez (test)
  - 1b Eklenti ve kokpit: canlı bantta Durdur düğmesi, Durduruluyor durumu, mesaj kos dur --kisi çalıştırır (kokpit testi)

## Etki

Kişi koşuyu panelden, eldeki işi bozmadan durdurur.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-31a|MOT-HRT-31a]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-31b|MOT-HRT-31b]], [[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-31|MOT-HRT-31]]
<!-- /yh:baglar -->
