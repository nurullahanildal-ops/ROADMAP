---
tur: fikir
id: F-0033
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-52, mot-kos-52a, mot-kos-52b, mot-kos-52c
ilerleme: 4/4
uygulandi: 2026-11-29
---
# F-0033 Canlı madde ara kaydı: yeni oturum ya da hesap sohbeti okumadan sürer, madde bitince silinir

## Amaç

Yürüyen maddenin ilerlemesi küçük bir kayıtta dursun; aynı ya da başka hesaptaki yeni oturum sohbeti okumadan (paket + ara kayıt) kaldığı yerden sürsün; madde bitince kayıt silinsin

## Kabul

- `yh ara KOD "yapılan" [--sirada "sıradaki adım"]` kayda satır ekler; kayıt `_durum/ara/<id>.md`, madde başına, boyutu sınırlı (test).
- Mekanik kısım model yazmadan dolar: değişen dosyalar, son test satırı, son adımlar; Stop kancası ve sürücü yazar, token yok (test).
- `/yh KOD` ve kos paketi kayıt varsa `ara kayıt:` satırlarını taşır, `PAKET_SINIRI` içinde; yeni oturum sohbet geçmişini okumaz (test).
- `yh bitti` ve `kos kaydet` TAMAM kaydı siler; döndü ve duraklat kaydı tutar (test).
- Sözleşme (`skills/yh/reference/kos.md`, işçi istemi): anlamlı her adımda (dosya bitti, test geçti) `yh ara` yazılır.

## Boyut gerekçesi

M: 3 madde; `kos.py` canlı kayıt, `kanca.py` Stop, `cli.py`, paket ve sözleşme. Mimari değişmez, mevcut canlı kayıt genişler.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Var: `kos.py:755 canli_madde` (`kos_canli.json`: madde, hesap, oturum), `kos.py:790 _adim_notu_ekle` (`CANLI.md` son adımlar; kod yazar, model okumaz), `kos.py:811 canli_temizle`, `canli_madde_kapandi`.
- Eksik: "ne yapıldı / sıradaki adım"; `CANLI.md` tek dosya, yeni maddede baştan yazılır, ikinci ajan (MOT-KOS-41) ile birden çok canlı madde olur: ara kayıt madde başına olmalı.
- Paket: `kos.py:607 paket` zaten `koruma.onceki_iz` satırlarını taşıyor (MOT-KOS-50d); ara kayıt satırları aynı yere girer.
- Platform: `claude --resume` tüm geçmişi okur (token) ve oturum config dizininde durduğu için hesaplar arası taşınmaz; tutmaz.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 1'de durdu (projede var, genişler); dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) canli_madde, CANLI.md, onceki_iz, paket

## Seçilen yol

Mevcut canlı kaydı madde başına küçük bir ara kayıtla genişletmek: mekanik kısmı kod yazar (token yok), ajan yalnız tek satır "yapılan / sıradaki" ekler; paket kaydı taşır, bitti siler.

## Neden hazırı değil

Resume pahalı ve hesaba bağlı; canlı kayıt hazır ama ilerleme özeti tutmuyor.

## Lisans

Yeni bağımlılık yok (standart kitaplık).

## Yapı taslağı

alan: MOT-KOS

- 1 Canlı madde ara kaydı: yeni oturum sohbeti okumadan sürer, madde bitince silinir
  - 1a Motor: yh ara KOD "yapılan" [--sirada], _durum/ara/<id>.md madde başına, boyut sınırı; bitti ve TAMAM kaydet siler (test)
  - 1b Mekanik doldurma: Stop kancası ve sürücü değişen dosya, son test satırı, son adımları kayda yazar; model token harcamaz (test)
  - 1c Paket ve sözleşme: paket ara kayıt satırlarını taşır; reference/kos.md ve işçi istemi anlamlı adımda yh ara der (test)

## Etki

Limit dolunca ya da oturum değişince iş kaybolmaz; yeni oturum ~1–2 KB ile kaldığı yerden sürer. F-0034 (hesap geçişi) ve F-0035 (Duraklat / Devam et) buna dayanır. Kararlar: K-0146, K-0148.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52a|MOT-KOS-52a]], [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52b|MOT-KOS-52b]], [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52c|MOT-KOS-52c]], [[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-52|MOT-KOS-52]]
<!-- /yh:baglar -->
