---
tur: fikir
id: F-0038
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 3
dogrulandi: evet
maddeler: mot-srg-10, mot-srg-10a, mot-srg-10b, mot-srg-10c, mot-srg-10d
ilerleme: 5/5
uygulandi: 2026-12-03
---
# F-0038 Bağlamsız gözden geçirme ve belge kod kayma raporu

## Amaç

Plan, fikir kartı ve karar onaya gitmeden sohbeti görmemiş okuyucu varsayım boşluğunu yakalasın; belge kayması düzenli raporlansın

## Kabul

- `yh sorgula --taze <kart>`: yalnız kart ve atıf verdiği dosyaları içeren istem paketi üretir; sohbet ve önceki çıktı girmez (test).
  Rubrikler (anlaşılırlık, eksik varsayım, uygulamaya hazırlık) `skills/yh/reference/` altında ayrı dosya.
- Alt ajan sonucu dosyaya yazılır, sohbete yalnız özet + yol; bulgular tekilleştirilip `yh sorgula` bulgu biçimine girer (test).
- Kayma raporu: MOT-VRM-5 belge-kod taraması (`sorgu_tara.py`) dönemsel `yh sorgula kayma` olarak sunulur; her farkta tek soru:
  belgeyi mi kodu mu düzelt.
- Kanıt kuralı: çıktı dosyasının varlığı tek başına "bitti" sayılmaz (dosya = başladı) (test).
- Standart kitaplık, ağ yok; alt ajan zinciri tek düzey (kos.md); unittest, ruff, mypy temiz.

## Boyut gerekçesi

M: istem paketi + rubrik dosyaları + bulgu birleştirme + var olan kayma taramasına sunum + kanıt kuralı; yeni tarayıcı yok.

## İç tarama

- `yh sorgula` (MOT-SRG, `sorgu.py`, `sorgu_tara.py`, `sorgu_uygula.py`): yanlış karar ve yanıltıcı belgeyi yakalar, ama aynı sohbet bağlamında.
- MOT-VRM-5: belge ve kod tutarlılığı (K-0177, K-0180) taraması var; dönemsel sunum ve "hangi taraf düzelsin" sorusu yok.
- kos.md: alt ajan tek düzey (kanca + auto mod engeli).
- `yh sor benzer "taze bağlamlı gözden geçirme"`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| google/elephant-goldfish-model | ? | ? | Apache-2.0 | Python / Markdown | 3 | uyarla | bağlamlı ajan taslak yazar, sohbeti görmemiş alt ajanlar rubrikle okur; `egm-drift-report` belge ↔ kod; "dosya var = başladı"; uzun çıktı dosyaya |
| obra/superpowers | ? | ? | MIT | Markdown | 2 | ilham | requesting-code-review: gözden geçirme ayrı alt ajana, yalnız gerekli bağlamla |
| anthropics/claude-plugins-official | ? | ? | Apache-2.0 | Markdown | 1 | ilham | code-review eklentisi: çok ajanlı gözden geçirme, bulgu süzme |

Liste kaynağı: serbest (kişinin verdiği bağlantı) + kurulu skill'ler.

## Sorgular

- fresh context subagent review design doc rubric
- documentation code drift report agent

## Seçilen yol

Uyarla (K-0198): EGM'nin bağlamsız okuyucu ve kayma raporu fikri yh sorgula'ya kendi yapımızla girer; eklenti kurulmaz.

## Neden hazırı değil

EGM eklenti kurulumu ister, çıktısı İngilizce ve kendi dosya düzeninde; yh kararına, bulgu biçimine ve onay turuna bağlanmaz.

## Lisans

Apache-2.0; kod alınmaz, yalnız yöntem. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-SRG

- 1 Bağlamsız gözden geçirme ve belge kod kayma raporu
  - 1a `yh sorgula --taze`: yalnız kart + atıf dosyaları içeren istem paketi ve rubrik dosyaları, test
  - 1b Alt ajan sonucu dosyaya, sohbete özet + yol; bulgu tekilleştirme ve sorgula biçimine birleştirme, test
  - 1c `yh sorgula kayma`: MOT-VRM-5 taramasının dönemsel sunumu, fark başına "belge mi kod mu" sorusu
  - 1d Kanıt kuralı: çıktı dosyasının varlığı bitti sayılmaz, test

## Etki

Onaydan önce kör nokta yakalanır; belge eskimesi birikmez; uzun gözden geçirme çıktısı sohbeti şişirmez.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10a|MOT-SRG-10a]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10b|MOT-SRG-10b]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10c|MOT-SRG-10c]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10d|MOT-SRG-10d]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10|MOT-SRG-10]]
<!-- /yh:baglar -->
