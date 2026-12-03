---
tur: fikir
id: F-0047
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 3
dogrulandi: evet
maddeler: mot-srg-11, mot-srg-11a, mot-srg-11b, mot-srg-11c
ilerleme: 4/4
uygulandi: 2026-12-03
---
# F-0047 Varsayım kaydı

## Amaç

Kararların dayandığı varsayımlar test yoluyla izlensin; çürüyen varsayım dayanan kararı sorgulatsın

## Kabul

- `yh varsayim ekle "<metin>" --test "<en ucuz test>" [--dayanan K-NNNN|<ID>]`: kimlik `V-NNNN`; durum açık / doğrulandı /
  çürüdü; kayıt `_durum/` altında (test).
- `yh varsayim sonuc V-NNNN dogrulandi|curudu --kanit "…"`: kanıtsız durum değişmez (test).
- `yh sorgula` varsayım merceği bulgusu kayda düşer (tekilleşir); çürüyen varsayım dayandığı kararı sorgula bulgusu yapar (test).
- `yh sor varsayimlar` niyeti ≤ 1 KB, açık en eski önce (test).
- Standart kitaplık; unittest, ruff, mypy temiz.

## Boyut gerekçesi

M: yeni kayıt + iki komut + sorgula bağlantısı + niyet.

## İç tarama

- `sorgu_paket.py` varsayım merceği ("yük taşıyan kararın dayandığı doğrulanmamış varsayım … en ucuz test") bulgu üretir; kalıcı
  izlenmez, test sonucu kaydedilmez.
- YAY-HER-15 (en riskli varsayım düzeltmesi) tek seferlik.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 3 | ilham | RAID kaydı: risk, varsayım, sorun, bağımlılık; kişi eylemiyle saklanır; kapanış çözüm metni ister; AGPL, kod alınmaz |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 1 | ilham | plan değişikliğinde gerekçe alanı (modified) |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 0 | reddet | varsayım kaydı yok |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | varsayım kaydı yok |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | varsayım kaydı yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- RAID log assumptions register
- assumption tracking test status decision

## Seçilen yol

İlham: RAID'in varsayım kolu, kendi kayıt dosyamız ve sorgula bağlantısıyla.

## Neden hazırı değil

ma-pmo Postgres + SQLAlchemy + AGPL; bize yalnız varsayım kolu gerekir, yerel JSON yeter.

## Lisans

Yalnız yöntem; AGPL kodu MIT depoya alınmaz. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-SRG

- 1 Varsayım kaydı | sade: Kararların dayandığı varsayımlar bir listede tutulur ve nasıl sınanacağı yazılır.
  - 1a Ekleme ve sonuç komutları, kanıtsız sonuç yok, test | sade: Varsayım eklenir, sınanınca doğrulandı ya da çürüdü diye kanıtla işaretlenir.
  - 1b Sorgula bağlantısı: mercek bulgusu kayda, çürüyen varsayım kararı sorgular, test | sade: Sorgulama bulduğu varsayımı listeye ekler; çürüyen varsayım ona dayanan kararı yeniden sorgulatır.
  - 1c Varsayımlar sorgu niyeti, kısa çıktı, test | sade: Açık varsayımlar kısa bir listeyle, en eskisi önce gösterilir.

## Etki

Yanlış varsayım kod yazılmadan sınanır; çürüyünce ona dayanan karar kendiliğinden sorgulanır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11a|MOT-SRG-11a]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11b|MOT-SRG-11b]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11c|MOT-SRG-11c]], [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11|MOT-SRG-11]]
<!-- /yh:baglar -->
