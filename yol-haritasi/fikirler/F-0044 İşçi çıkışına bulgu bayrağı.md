---
tur: fikir
id: F-0044
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 3
dogrulandi: evet
maddeler: mot-kos-63, mot-kos-63a, mot-kos-63b
ilerleme: 3/3
uygulandi: 2026-12-02
---
# F-0044 İşçi çıkışına bulgu bayrağı

## Amaç

İşçi maddeyi kapatırken plan varsayımını değiştiren bulgu ya da başka işi etkileyen değişiklik bayrakla görünür olsun

## Kabul

- yh-isci çıkış satırı isteğe bağlı `bayrak: bulgu|uyum` + en çok 80 karakter not alır; eski satır biçimi aynen geçerli (test).
- Kos bayrağı olay günlüğüne `bayrak` alanıyla yazar; `yh kos durum`, `yh devir` ve yapılanlar raporu bayraklı kapanışı gösterir (test).
- Bayrak kilometre kapısına (F-0043) girdi olur.
- `.claude/agents/yh-isci.md` korunan yol: değişiklik ana oturumda kişi onayıyla (kos işçisi yazmaz).

## Boyut gerekçesi

S: çıkış ayrıştırıcıya bir alan, olaya bir alan, üç görünüme tek satır.

## İç tarama

- yh-isci çıkışı `durum: bitti | kapanmadı | soru` + neden; bulgu bildirimi yok.
- `yh ekle --bulundu` yeni işi, `yh sorun` engeli kaydeder; plan varsayımını değiştiren ama iş olmayan bulgu kaybolur.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 3 | ilham | görev raporu `important_findings` / `compatibility_issues` bayrakları; bayrak yöneticiyi incelemeye zorlar |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | yürütücü raporu; zorunlu denetim geçmezse görev blocked kalır |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 1 | ilham | kanıt atıflı doğrulama kararı (VERIFIED / CHALLENGE) |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | işçi raporu yok |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | yürütücü yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- agent task report important findings flag
- multi agent worker report review

## Seçilen yol

İlham: iki bayrak kendi işçi satırımıza; yeni dosya yok.

## Neden hazırı değil

APM raporu ayrı veriyolu dosyası ve YAML; bizim işçi tek satır döner, kanıt `yh bitti`de.

## Lisans

Yalnız yöntem; yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 İşçi çıkışına bulgu bayrağı | sade: İşi bitiren yardımcı, planı değiştiren bir şey gördüyse bunu işaretle bildirir.
  - 1a İşçi satırına isteğe bağlı bayrak ve kısa not; kos olay günlüğüne yazar, test | sade: Yardımcının tek satırlık cevabına önemli bulgu ya da başka işi etkiler işareti eklenebilir ve kayda geçer.
  - 1b Bayraklı kapanış koşu durumu, devir ve yapılanlar raporunda görünür, test | sade: İşaretli işler koşu ekranında, oturum sonu kartında ve yapılanlar raporunda görünür.

## Etki

Plan varsayımını bozan bulgu sessizce kaybolmaz; kilometre kapısı neyi yeniden sınayacağını bilir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63a|MOT-KOS-63a]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63b|MOT-KOS-63b]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63|MOT-KOS-63]]
<!-- /yh:baglar -->
