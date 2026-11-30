---
tur: fikir
id: F-0032
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-43, mot-bas-43a, mot-bas-43b, mot-bas-43c, mot-bas-43d, mot-bas-44, mot-bas-44a, mot-bas-44b, mot-bas-44c
ilerleme: 9/9
uygulandi: 2026-11-30
---
# F-0032 Brandkit oluşturucu: token, tema, kontrast; değişince UI işleri gözden geçirilir

## Amaç

UI/UX'in tasarım dili tek yerden üretilsin, sürekli güncellenebilsin, değişince etkilenen UI işleri görünsün.

## Kabul

Brandkit yoksa amaçtan 3 yön istemi, tek soruda seçim; seçilen yön `tokens.json` (DTCG: OKLCH renk merdiveni, yazı, boşluk,
köşe), `theme.css` (açık / koyu değişkenler), `BRAND.md` (ton, logo kullanımı, yapılır / yapılmaz) yazar; metin / arka plan
çiftleri WCAG AA (≥ 4.5) geçmezse yazılmaz; `[tasarim] brandkit` yol + sürüm; kurulu brandkit / ui-ux-pro-max skill'e devirde
çıktıyı yh doğrular; sürüm değişince `brandkit::` taşıyan UI maddelerine gözden geçir maddesi. Bilinen kontrast değerleriyle test.

## Boyut gerekçesi

L: yön seçimi, üç çıktı dosyası, OKLCH merdiveni ve kontrast kapısı (stdlib), kurulu skill'e devir + doğrulama, sürüm bağı ve
gözden geçir maddesi, UI/UX faktör planına bağ.

## İç tarama

- `yh sor benzer`: aynı iş yok.
- Yeniden kullanılacak: `hat.brandkit_bul` + `yh hat kararlar istem`.
- `yh sor ne_karar_verildi` (brandkit, tasarım, indirme): aynı konuda karar yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| plugin87/ux-ui-agent-skills | 3246 | 2026-11-18 | MIT | ? | ? | uyarla | DTCG token, OKLCH renk merdiveni, theme.css, WCAG kapıları; kuruluysa üretim ona devredilir |
| nextlevelbuilder/ui-ux-pro-max-skill | 155497 | 2026-11-28 | MIT | ? | ? | kullan | kuruluysa devir: stil / renk / yazı veritabanı |
| glebis/claude-skills | 416 | 2026-11-26 | MIT | ? | ? | ilham | design-tokens, DTCG 2025.10 → CSS |
| style-dictionary/style-dictionary | 4901 | 2026-11-03 | Apache-2.0 | ? | ? | ilham | token → platform derleme |
| bmad-code-org/BMAD-METHOD | 55859 | 2026-11-28 | MIT | ? | ? | ilham | UX bölümü örnek; asıl kullanım F-0029 ve F-0031; ad kullanılmaz (marka notu) |

Tarama 2026-11-28, GitHub API (yıldız / son push / lisans). Dil ve uyum taramada kaydedilmedi.

## Sorgular

- `yh sor benzer`: brandkit, tasarım dili, tema
- `yh sor ne_karar_verildi`: brandkit, tasarım, indirme
- GitHub API depo bilgisi: plugin87/ux-ui-agent-skills, nextlevelbuilder/ui-ux-pro-max-skill, glebis/claude-skills,
  style-dictionary/style-dictionary, bmad-code-org/BMAD-METHOD

## Seçilen yol

Uyarla (K-0144): akış yh'de, stdlib token + tema + kontrast; kurulu plugin87 brandkit / ui-ux-pro-max varsa üretim ona
devredilir, çıktıyı yh doğrular.

## Neden hazırı değil

Hazır skill'ler tasarım dilini üretir ama haritaya bağlamaz: sürüm, `brandkit::` bağı, gözden geçir maddesi ve WCAG kapısıyla
kayıt yok. Motor stdlib Python, adaylar başka dilde: kod kopyalanmaz, yalnız alan ve şablon örnek alınır.

## Lisans

plugin87/ux-ui-agent-skills MIT: yalnız şablon ve şema alanı (DTCG token alanları), lisans notuyla; kod kopyalanmaz.
ui-ux-pro-max MIT: kuruluysa ayrı skill olarak çalışır, depoya kod girmez. glebis/claude-skills, style-dictionary ve BMAD yalnız
ilham. İndirme ve kurulum kişiye sorulur (CLAUDE.md sınırı).

## Yapı taslağı

alan: MOT-BAS

- 1 Üretim | sade: Projenin renk, yazı ve tema dili tek yerden üretilir.
  - 1a Yön seçimi: hat kararlar istem genişler, amaçtan 3 yön, tek soru | sade: Amaçtan üç tasarım yönü önerilir, kişi tek soruda birini seçer.
  - 1b tokens.json + theme.css + BRAND.md; OKLCH merdiveni; stdlib | sade: Seçilen yön renk, yazı ve tema dosyalarına ve marka notuna yazılır.
  - 1c WCAG kontrast kapısı: metin ve arka plan çifti en az 4.5 | sade: Okunması zor renk çifti varsa tasarım dili yazılmaz.
  - 1d Kurulu brandkit ya da ui-ux-pro-max skill'e devir + yh doğrulaması | sade: Kurulu tasarım aracı varsa üretimi o yapar, sonucu yh denetler.
- 2 Sürekli güncelleme | sade: Tasarım dili değişince etkilenen arayüz işleri görünür.
  - 2a Sürüm + brandkit bağı: tasarım ayarında yol ve sürüm, maddelerde brandkit alanı | sade: Tasarım dilinin sürümü tutulur, arayüz işleri ona bağlanır.
  - 2b Sürüm değişince brandkit bağlı UI maddelerine gözden geçir maddesi | sade: Sürüm değişince bağlı arayüz işleri için gözden geçirme işi açılır.
  - 2c UI/UX faktör planına bağ; bilinen kontrast değerleriyle testler | sade: Tasarım dili arayüz planına bağlanır; testler yazılır.

## Etki

`hat.brandkit_bul` ve `yh hat kararlar istem`, `[tasarim] brandkit` ayarı, token / tema / kontrast üretimi (stdlib), madde alanı
`brandkit::`, gözden geçir maddesi; testler. 2c F-0031'in onaylı bölüm bağına (1c) bağlı. Karar K-0144.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43a|MOT-BAS-43a]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43b|MOT-BAS-43b]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43c|MOT-BAS-43c]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43d|MOT-BAS-43d]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-43|MOT-BAS-43]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44a|MOT-BAS-44a]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44b|MOT-BAS-44b]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44c|MOT-BAS-44c]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-44|MOT-BAS-44]]
<!-- /yh:baglar -->
