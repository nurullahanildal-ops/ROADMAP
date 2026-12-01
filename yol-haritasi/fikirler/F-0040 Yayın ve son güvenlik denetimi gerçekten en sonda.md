---
tur: fikir
id: F-0040
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-60, mot-kos-60a, mot-kos-60b, mot-kos-60c, mot-kos-60d
ilerleme: 5/5
uygulandi: 2026-12-01
---
# F-0040 Yayın ve son güvenlik denetimi gerçekten en sonda

## Amaç

Son evre maddesi (yayın) ve son güvenlik denetimi proje bitmeden sıraya giremesin; kişi onayı ya da cevabı kapıyı açmasın

## Kabul

- `sira.son_kapisi`: kişi onayı / cevabı kapıyı açmaz; yalnız `yh evre ac son` ya da son dışı açık yaprak kalmaması açar (test:
  onaylı YAY maddesi açık iş varken `bekleme_nedeni` döner).
- `sira.one_alinanlar` ve panel isteği son evre maddesini öne çekmez (test).
- `sira.imlec`: `[/]` son evre maddesi kapı kapalıyken imleç olmaz, `[ ]`'e döner; nedeni devir kartında yazar (test).
- Son güvenlik denetimi maddesi (`sonmadde`) aynı kurala girer (test). TASARIM §5 ve kos.md güncel (K-0205).

## Boyut gerekçesi

S: tek modülde (`sira.py`) üç noktada kural + testler + iki belge satırı.

## İç tarama

- Kök neden ölçüldü (2026-12-01): `son_kapisi()` `onayli(m)` ise kapıyı açıyor. YAY-HER-12a'da S-0051 sorununa verilen cevap
  (`cevap` + `kapi_onay` olayları) maddeye onay yazdı → `evre=son, onayli=True, kapi=None`. `one_alinanlar()` cevaplanan maddeyi öne
  alıyor (sıra anahtarında 2. sırada), `imlec()` `[/]` maddeyi her şeyden önce döndürüyor.
- YAY-HER-15 doğru bekliyor (onaysız, kapı kapalı): kural onaysız maddede çalışıyor, açık yalnız onay yolu.
- `yh sor benzer "yayın güvenlik işleri en sonda sıralama"`: benzer kayıt yok.

## Dış tarama

Merdiven 1: projede var olan kural düzeltilir; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- İç: `yh sor benzer "yayın güvenlik işleri en sonda sıralama"`; `sira.son_kapisi / onayli / one_alinanlar / imlec` kod okuması
- İç: olay günlüğünde YAY-HER-12a olayları (`cevap`, `kapi_onay`)

## Seçilen yol

Kendimiz: `sira.py` kapısı onay yolunu kapatır; tek açılış `yh evre ac son` ya da proje bitişi.

## Neden hazırı değil

İç kural hatası; hazır yapı söz konusu değil.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Yayın ve son güvenlik denetimi gerçekten en sonda
  - 1a Son evre kapısı kişi onayı ya da cevabıyla açılmaz; yalnız `yh evre ac son` ya da proje bitişi, test
  - 1b Cevapla öne alma ve panel isteği son evre maddesini öne çekmez, test
  - 1c Kapı kapalıyken `[/]` son evre maddesi imleç olmaz, `[ ]`'e döner; nedeni devir kartında, test
  - 1d Son güvenlik denetimi maddesi aynı kurala girer; TASARIM §5 ve kos.md güncel, test

## Etki

Yayın ve son güvenlik denetimi bir daha harita bitmeden koşuya girmez; koşu zamanı açık işlere gider.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-60a|MOT-KOS-60a]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-60b|MOT-KOS-60b]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-60c|MOT-KOS-60c]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-60d|MOT-KOS-60d]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-60|MOT-KOS-60]]
<!-- /yh:baglar -->
