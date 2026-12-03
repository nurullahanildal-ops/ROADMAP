---
tur: fikir
id: F-0048
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 3
dogrulandi: evet
maddeler: mot-vrm-20, mot-vrm-20a, mot-vrm-20b
ilerleme: 3/3
uygulandi: 2026-12-03
---
# F-0048 Kişiyi bekleme süresi

## Amaç

Kişiye sorulan soruların ne kadar beklediği görünsün; eski soru hatırlatılsın, raporda bekleme süresi yer alsın

## Kabul

- `yh sor bekleyen_sorular` her soruya yaş (gün) yazar; yaş sorunun açıldığı olaydan (test).
- Cevaplanan sorularda açılış → cevap süresi olaydan ölçülür; yapılanlar raporu ve `yh kos olcum` "kişiyi bekleyerek geçen süre"
  (toplam, ortanca) verir (test).
- Eşikten (varsayılan 2 gün) eski açık soru varsa kaldığımız yer ve devir tek satır ekler: "en eski soru N gündür bekliyor: <ID>" (test).
- Çıktı sınırları (≤ 1 KB) korunur.

## Boyut gerekçesi

S: iki zaman damgası farkı, üç görünüme tek satır, bir ayar.

## İç tarama

- `sorgu.py` bekleyen_sorular yaşsız.
- `olcum.py` madde ölçümü (MOT-VRM-2a) jeton ve süre ölçer; kişi bekleme süresi yok.
- `saglik.py` "uzun yarım" ile `[/]` yaşını verir; soru yaşı yok.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 3 | ilham | ölçü eksenlerinde onay gecikmesi (approval delay); dikkat listesi: 2 günden eski onay sayısı ve en eskisi |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | yüksek öncelikte onay noktası |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 0 | reddet | ölçü yok |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | ölçü yok |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | ölçü yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- approval delay KPI human in the loop agents
- waiting approvals oldest dashboard

## Seçilen yol

İlham: onay gecikmesi ölçüsü ve en eski bekleyen hatırlatması, olay günlüğünden.

## Neden hazırı değil

ma-pmo panosu ve veritabanı ister; bizde olay günlüğündeki iki zaman damgası yeter.

## Lisans

Yalnız yöntem; yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-VRM

- 1 Kişiyi bekleme süresi | sade: Kişiye sorulan soruların ne kadar beklediği görünür ve ölçülür.
  - 1a Bekleyen sorulara yaş, cevap süresi ölçümü, test | sade: Bekleyen her sorunun kaç gündür beklediği yazılır; cevaplananların bekleme süresi ölçülür.
  - 1b Eski soru hatırlatması ve raporda bekleme süresi, test | sade: İki günden eski soru varsa oturum açılışında hatırlatılır; raporda toplam bekleme görünür.

## Etki

Kişi kapısında bekleyen iş unutulmaz; koşunun neyi beklediği sayıyla görünür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20a|MOT-VRM-20a]], [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20b|MOT-VRM-20b]], [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20|MOT-VRM-20]]
<!-- /yh:baglar -->
