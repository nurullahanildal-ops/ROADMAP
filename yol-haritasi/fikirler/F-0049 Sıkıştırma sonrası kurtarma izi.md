---
tur: fikir
id: F-0049
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 3
dogrulandi: evet
maddeler: mot-bey-9, mot-bey-9a, mot-bey-9b
ilerleme: 3/3
uygulandi: 2026-12-03
---
# F-0049 Sıkıştırma sonrası kurtarma izi

## Amaç

Sohbet sıkıştırılınca hangi bilginin özetten yeniden kurulduğu kayda geçsin, devir kartı bunu söylesin

## Kabul

- Sıkıştırmadan sonraki ilk açılış (SessionStart `source: compact`) olay günlüğüne `kurtarma` yazar: yürüyen madde ve ara kayıt yolu (test).
- `yh devir` o oturumda kurtarma varsa tek satır: "bu oturumun bir kısmı özetten yeniden kuruldu: <madde>; ilk elden değil" (test).
- Kurtarma olayı imleci ve sırayı değiştirmez; kos sürücüsünde (`YH_KOS_SURUCU`) çalışmaz (test).

## Boyut gerekçesi

S: kancaya bir dal, bir olay, devire bir satır.

## İç tarama

- `kanca.py` PreCompact (MOT-VRM-4b) yürüyen işin ara kaydını yazar.
- SessionStart kancaları yalnız `source: startup` işler; `compact` kaynağı için olay yok.
- Devir kartı bilginin özetten geri kurulduğunu söylemez.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 3 | ilham | recover komutu: sıkıştırma sonrası başlangıç belgelerini yeniden oku, olayı not et; devirde özetten kurulan kısmı belirt |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | duraklatılan görevin korunması, yedekten dönüş |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 1 | ilham | durum kaydı (checkpointer) ve yeniden oynatma |
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 0 | reddet | kurtarma yok |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 0 | reddet | kurtarma yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- context compaction recovery agent handoff log
- reconstructed context first hand handoff

## Seçilen yol

İlham: kurtarma olayı ve devirde yeniden kurulan uyarısı, var olan PreCompact ara kaydının üstüne.

## Neden hazırı değil

APM istemi elle komut ister; bizde kanca kendiliğinden yazar, model çağrılmaz.

## Lisans

Yalnız yöntem; yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BEY

- 1 Sıkıştırma sonrası kurtarma izi | sade: Sohbet kısaltılınca hangi bilginin özetten geri kurulduğu kayda geçer.
  - 1a Sıkıştırmadan sonraki ilk açılışta kurtarma olayı, test | sade: Sohbet kısaltıldıktan sonraki ilk açılışta bunun olduğu ve hangi işin sürdüğü kaydedilir.
  - 1b Devir kartında yeniden kuruldu satırı, test | sade: Oturum sonu kartı bilginin bir kısmının özetten geri kurulduğunu söyler.

## Etki

Sonraki oturum hangi bilginin ilk elden olmadığını bilir; özetten gelen yanlış kesin bilgi sayılmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9a|MOT-BEY-9a]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9b|MOT-BEY-9b]], [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9|MOT-BEY-9]]
<!-- /yh:baglar -->
