---
tur: fikir
id: F-0035
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-hrt-37, mot-hrt-37a, mot-hrt-37b, mot-hrt-37c, mot-hrt-37d
ilerleme: 5/5
uygulandi: 2026-11-29
---
# F-0035 Kokpitte Duraklat ve Devam et: başlamış maddeyi hemen ara kayıtla bırak, sonra sür

## Amaç

Başlamış maddeyi (kos sürücüsü, alt ajan ya da bu sohbet) kokpitten hemen duraklat, ara kayıtla bırak; Devam et ile aynı ya da öbür hesapta sür; Durdur bugünkü gibi kalır

## Kabul

- `yh duraklat [KOD]` işaret yazar; canlı kayıtta "duraklatıldı"; olaylar `duraklat` / `devam` (test).
- PreToolUse kancası tüm araçlarda işarete bakar (işaret yoksa hemen döner); `yh ara` dışındaki araç çağrısını reddeder, neden "kişi duraklattı: yh ara yaz, dur"; alt ajanın çağrısı da reddedilir; ara kayıt yazılınca `continue:false` ile oturum durur (test).
- Sürücü: duraklatılan işçi deneme sayılmaz, ara kayıt kalır, sürücü durur; kancası kurulu olmayan hesapta süre sonunda işçi sonlanır, mekanik ara kayıt yazılır (test).
- `yh devam [KOD]` işareti kaldırır; sürücü duraklatıldıysa yeniden başlar, sohbet maddesi için `/yh KOD` önerir; paket ara kaydı taşır (test).
- Kokpit canlı bandı: Durdur (bugünkü, madde bitince) + Duraklat + Devam et; kartta "Duraklatıldı · ara kayıt N satır"; Devam et hesap seçebilir (kokpit testi).

## Boyut gerekçesi

M: 4 madde; motor komutu, kanca, sürücü, eklenti. Durdur işareti ve canlı bant hazır, aynı desen.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Var: F-0024 / MOT-HRT-31 Durdur (`kos.py:1966 dur_iste`, işaret `_durum/kos_dur_istegi`; sürücü yalnız madde arasında bakar). Karar K-0147: Durdur böyle kalır; Duraklat ayrı ve hemen.
- Kanca: `hooks/hooks.json` PreToolUse yalnız `Bash|PowerShell` (`kanca.py:286 git`); tüm araçlara açılınca her çağrıda bir süreç: işaret yoksa erken dönüş şart.
- Eklenti: `extension.js` `canliDurum` (`durIstegi`), `durKomutu`; kokpit canlı bant.
- Açık bağ: MOT-KOS-41 (ikinci ajan, birden çok canlı madde): işaret madde başına olabilmeli.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 2'de durdu (projede Durdur işareti var; Claude Code kancaları PreToolUse reddi ve `continue:false` ile oturumu durdurur). Dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) dur_iste, kos_dur_istegi, hooks.json, canliDurum

## Seçilen yol

Durdur'un işaret desenini hemen etkili bir Duraklat işaretiyle tekrarlamak: kanca ajanı (alt ajan dahil) ara kayda yönlendirip durdurur, sürücü deneme saymadan durur; Devam et işareti kaldırır ve işi ara kayıttan sürdürür.

## Neden hazırı değil

Claude Code'un kendi durdurma düğmesi yh maddesini ve ara kaydı bilmez; kos sürücüsünü de durdurmaz.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Kokpitte Duraklat ve Devam et: başlamış maddeyi hemen ara kayıtla bırak, sonra sür
  - 1a Motor: yh duraklat / yh devam, işaret dosyası, canlı kayıtta duraklatıldı, olaylar (test)
  - 1b Kanca: PreToolUse tüm araçlarda işarete bakar, yh ara dışını reddeder (alt ajan dahil), ara kayıt yazılınca continue:false (test)
  - 1c Sürücü: duraklatılan işçi deneme sayılmaz, sürücü durur; kancasız hesapta süre sonunda işçi sonlanır, mekanik ara kayıt (test)
  - 1d Eklenti ve kokpit: canlı bantta Duraklat ve Devam et, Duraklatıldı durumu, Devam et hesap seçebilir (kokpit testi)

## Etki

Kişi işi bozmadan hemen durdurur, sonra aynı ya da öbür hesapta kaldığı yerden sürer. 1a MOT-KOS-52a'ya, 1d F-0034'ün eklenti maddesine bağlı. Kararlar: K-0146, K-0147, K-0148.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37a|MOT-HRT-37a]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37b|MOT-HRT-37b]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37c|MOT-HRT-37c]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37d|MOT-HRT-37d]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-37|MOT-HRT-37]]
<!-- /yh:baglar -->
