---
tur: fikir
id: F-0046
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: S
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-75, mot-bas-75a, mot-bas-75b
ilerleme: 3/3
uygulandi: 2026-12-02
---
# F-0046 Başlangıç hattında kısıtlar, var olan malzeme ve açık uçlu son soru

## Amaç

Yeni projede amaç aşaması kısıtları ve var olan malzemeyi de toplasın, tur sonunda atlananı yakalasın

## Kabul

- `hat.md` amaç aşamasına kısıtlar (süre, donanım / platform, bütçe, yasal) ve var olan malzeme (not, prototip, tasarım, eski kod)
  girer; tur başına en çok 4 soru kuralı korunur, notta yazan sorulmaz.
- Tur sonunda süzgeçten geçen tek açık uçlu soru ("atlanan ne var?"); cevap `yh karar --konu amac`.
- Kişi kabul ölçütü vermezse ölçülebilir ölçüt önerilir (kilometre `--bitti`).
- `yh hat` testleri yeşil; amaç aşaması kanıtı (karar kimlikleri) değişmez.

## Boyut gerekçesi

S: skill metni + gerekirse amaç kanıt denetimine iki karar konusu; yeni komut yok.

## İç tarama

- Hat amaç aşaması: amaç, hedef kullanıcı, kapsam dışı, kilometre + MVP. Kısıt ve var olan malzeme sorulmuyor.
- Açık uçlu kapanış sorusu yok; faktör planları (`hat_plan.py`) kısıtları sonradan dolaylı toplar.
- `yh sor benzer`: benzer kayıt yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| gannonh/agent-pm | 31 | 2025-10-27 | MIT | TS | 3 | ilham | görüşme aşamaları: genel bakış, hedef + paydaş, kısıtlar, teknoloji, zaman + evre, özellik, gözden geçirme |
| skogai/skogai-pm | 1 | 2026-08-11 | MPL-2.0 | Markdown / JS | 3 | ilham | bağlam toplama: tur 1 var olan malzeme ve vizyon; her tur sonunda açık uçlu soru; kabul ölçütü yoksa öner |
| sysadminanywhere/workrelay | 1 | 2026-11-08 | Apache-2.0 | JS | 1 | ilham | planlayıcıda hedef + kısıtlar alanı |
| shiquda/roadmap-skill | 81 | 2026-03-18 | MIT | TS | 1 | ilham | proje şablonları (web, mobil, yapay zekâ) |
| ma-pmo/ma-pmo-ext | 0 | 2026-11-29 | AGPL-3.0 | Python | 0 | reddet | proje açılış görüşmesi yok |

Liste kaynağı: serbest (kişinin verdiği bağlantı; K-0207). Depolar GitHub API ile okundu, indirilmedi.

## Sorgular

- project brief interview stages constraints
- context gathering open ended question rounds

## Seçilen yol

İlham: iki soru başlığı ve kapanış sorusu hat amaç aşamasına; metin kopyalanmaz.

## Neden hazırı değil

agent-pm görüşmesi model API ile; APM istemi MPL-2.0 ve İngilizce; bizim hat süzgeçli, kararlı ve Türkçe.

## Lisans

Yalnız yöntem; yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Amaç aşamasında kısıtlar, var olan malzeme ve açık uçlu son soru | sade: Yeni projeye başlarken süre, donanım, bütçe gibi sınırlar ve elde olan malzeme de sorulur.
  - 1a Kısıtlar ve var olan malzeme soruları, dört soru sınırı korunur | sade: Başlangıç sorularına sınırlar ve elde olan not, çizim, eski kod eklenir; soru sayısı artmaz.
  - 1b Tur sonu tek açık uçlu soru ve ölçülebilir kabul önerisi, test | sade: Tur sonunda atlanan bir şey var mı diye sorulur; bitti ölçütü yoksa ölçülebilir bir öneri sunulur.

## Etki

Plan, sonradan çıkan sınır (donanım, süre) yüzünden yeniden kurulmaz; elde olan malzeme baştan kullanılır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75a|MOT-BAS-75a]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75b|MOT-BAS-75b]], [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75|MOT-BAS-75]]
<!-- /yh:baglar -->
