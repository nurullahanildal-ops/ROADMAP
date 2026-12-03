---
tur: fikir
id: F-0045
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 3
dogrulandi: evet
maddeler: mot-cek-16, mot-cek-16a, mot-cek-16b
ilerleme: 3/3
uygulandi: 2026-12-03
---
# F-0045 Bölünme adayı puanı

## Amaç

Çok büyük ya da yanlış boyutlanmış madde kos'a girmeden bölünme önerisi alsın

## Kabul

- Saf fonksiyon: kabul uzunluğu, `dosyalar::` sayısı, bağımlılık sayısı, boyut, alt madde yokluğu, teknik terim sayısı → 1–10;
  aynı girdi aynı çıktı (test).
- `yh dogrula` ve `yh saglik` eşik üstündeki (varsayılan 6, ayarla değişir) alt maddesiz açık maddeyi "bölünmesi önerilir:
  yh plan <ID>" diye uyarır; hata değil, kapanışı durdurmaz (test).
- `THIRD_PARTY.md`: agent-pm MIT atıf satırı (sezginin kaynağı).
- Standart kitaplık; model çağrısı yok; unittest, ruff, mypy temiz.

## Boyut gerekçesi

S: tek saf fonksiyon + iki uyarı satırı + ayar anahtarı + atıf dosyası.

## İç tarama

- Boyut L / `kisi::` → `yh plan` kuralı var (skill kural 4); yanlış boyutlanmış S / M madde yakalanmaz.
- `dogrula.py` biçim, kimlik, bağımlılık ve döngü denetler; büyüklük sinyali yok.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 3 | uyarla | `apm_complexity`: açıklama / ayrıntı uzunluğu, bağımlılık sayısı, öncelik, teknik terim → taban puan + eşik 5 → önerilen alt görev |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 2 | ilham | bölme ilkesi: bağımsız doğrulama isteyen adım ayrı görev olur |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 0 | reddet | bölme sinyali yok |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 0 | reddet | iş kırılımı sayısal değil |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | bölme yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- task complexity score expand subtasks heuristic
- work breakdown decomposition principles agent

## Seçilen yol

Uyarla: agent-pm sezgisinin model öncesi sayısal kısmı Python'a aktarılır; model kısmı alınmaz. skogai bölme ilkesi uyarı metnine.

## Neden hazırı değil

agent-pm MCP sunucusu ve model API ister (ilke 8); bize yalnız birkaç satırlık sayısal sezgi gerekir.

## Lisans

MIT (agent-pm): sayısal sezgi uyarlanır, `THIRD_PARTY.md` atıf satırı. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-CEK

- 1 Bölünme adayı puanı | sade: Çok büyük ya da yanlış boyutlanmış iş, başlamadan önce bölünmesi için işaretlenir.
  - 1a Saf puan fonksiyonu, ayar eşiği ve atıf satırı, test | sade: İşin metin uzunluğu, dosya ve bağımlılık sayısından bir ile on arası puan hesaplanır.
  - 1b Denetim ve sağlıkta eşik üstü alt maddesiz madde için plan önerisi, test | sade: Puanı yüksek ve alt işi olmayan iş için denetim önce plan yazılmasını önerir.

## Etki

Büyük iş tek oturuma sığmadan başlamaz; kos yarıda kalan madde sayısı düşer.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16a|MOT-CEK-16a]], [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16b|MOT-CEK-16b]], [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16|MOT-CEK-16]]
<!-- /yh:baglar -->
