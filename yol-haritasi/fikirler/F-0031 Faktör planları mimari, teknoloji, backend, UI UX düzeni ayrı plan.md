---
tur: fikir
id: F-0031
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: L
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-40, mot-bas-40a, mot-bas-40b, mot-bas-40c, mot-bas-41, mot-bas-41a, mot-bas-41b, mot-bas-42, mot-bas-42a
ilerleme: 9/9
uygulandi: 2026-11-30
---
# F-0031 Faktör planları: mimari, teknoloji, backend, UI/UX düzeni ayrı plan

## Amaç

Yeni ya da yarım projede mimari, teknoloji, backend ve UI/UX düzeni için ayrı, onaylı, bölüm bölüm okunan plan.

## Kabul

Hatta `kararlar`dan sonra `planlar` aşaması; `yh hat planlar ekle|taslak|sor|uygula|gec`; şablon `faktor` tablosu bölümleri
(bağlam, seçenekler, karar, yapı, riskler, açık sorular; spec-kit / BMAD'den uyarlanmış, lisans notlu); Claude benzer kartı
bulgularıyla doldurur; her plan tek soruda onaylanır (`imza::`); onaylı bölüm dal maddelerine `kaynak::` olur (`yh kaynak`
yalnız o bölümü okur: token tasarrufu); yarım projede `yarim mimari / backend / yapi` bulguları taslağı doldurur (var olan,
öneri, değişim maliyeti); boşluk analizi aşamayı tanır. Test ile.

## Boyut gerekçesi

L: dört faktör ve ortak bölüm şablonu, yeni hat aşaması ve komutları, dal maddelerine kaynak bağı, yarım proje bulgularından
taslak, boşluk analizi ve tasarım belgesi.

## İç tarama

- `yh sor benzer`: aynı iş yok.
- Yeniden kullanılacak: `yh hat kararlar` + `yarim mimari / backend / yapi`.
- `yh sor ne_karar_verildi` (mimari, tasarım): aynı konuda karar yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 152666 | 2026-11-26 | MIT | ? | ? | uyarla | plan şablonu bölüm başlıkları |
| bmad-code-org/BMAD-METHOD | 55859 | 2026-11-28 | MIT | ? | ? | uyarla | mimar / UX bölümleri; ad kullanılmaz (marka notu) |
| Fission-AI/OpenSpec | 75938 | 2026-11-28 | MIT | ? | ? | ilham | değişiklik önerisi → plan farkı |
| joelparkerhenderson/architecture-decision-record | 17548 | 2026-11-21 | karışık | ? | ? | ilham | ADR; karşılığı var olan K-NNNN notu |
| nextlevelbuilder/ui-ux-pro-max-skill | 155497 | 2026-11-28 | MIT | ? | ? | ilham | UI/UX faktörünün konu listesi (stil, renk, yazı); asıl kullanım F-0032 |

Tarama 2026-11-28, GitHub API (yıldız / son push / lisans). Dil ve uyum taramada kaydedilmedi.

## Sorgular

- `yh sor benzer`: mimari planı, teknoloji planı, backend planı, UI/UX düzeni
- `yh sor ne_karar_verildi`: mimari, tasarım
- GitHub API depo bilgisi: github/spec-kit, bmad-code-org/BMAD-METHOD, Fission-AI/OpenSpec,
  joelparkerhenderson/architecture-decision-record, nextlevelbuilder/ui-ux-pro-max-skill

## Seçilen yol

Uyarla (K-0145): spec-kit + BMAD bölüm başlıkları örnek; her faktör ayrı plan dosyası (`planlar/<faktör>.md`), kararlar K-NNNN.

## Neden hazırı değil

Hazır çerçeveler kendi ajan ve komut düzenini getirir. yh'de plan hat aşamasına, kişi onayına (`imza::`) ve dal maddelerine
`kaynak::` bağıyla bağlanmalı, bölüm bölüm okunmalı (token tasarrufu); bu katman hazırda yok.

## Lisans

spec-kit MIT, BMAD MIT (marka notu: ad kullanılmaz): yalnız bölüm başlığı, lisans notuyla; kod kopyalanmaz. OpenSpec, ADR
deposu ve ui-ux-pro-max yalnız ilham. İndirme kişiye sorulur (CLAUDE.md sınırı).

## Yapı taslağı

alan: MOT-BAS

- 1 Faktör planı çatısı | sade: Mimari, teknoloji, backend ve arayüz düzeni için ayrı plan kurulur.
  - 1a Şablonda faktör tablosu (mimari, teknoloji, backend, uiux) + bölüm başlıkları | sade: Her plan aynı bölümlerle başlar: bağlam, seçenekler, karar, yapı, riskler.
  - 1b yh hat planlar komutları: planlar klasöründe dosya, tek tur onay, imza | sade: Plan taslağı yazılır, kişi tek soruda onaylar, onay imzayla kaydedilir.
  - 1c Onaylı bölüm dal maddelerine kaynak olur; yh hat maddeler bundan beslenir | sade: İş yapılırken planın yalnız ilgili bölümü okunur, boşa okuma olmaz.
- 2 Yarım projede | sade: Yarım projede var olan mimari ve kod düzeni plana yazılır.
  - 2a Mimari, backend ve yapı bulguları plan taslağına (var olan, öneri, değişim maliyeti) | sade: Yarım projede bulunanlar, öneri ve değiştirme maliyetiyle plana girer.
  - 2b Boşluk analizine planlar aşaması | sade: Eksik adım denetimi plan aşamasını da tanır.
- 3 Testler ve belge | sade: Faktör planları testle denetlenir ve tasarım belgesine yazılır.
  - 3a Testler ve TASARIM bölümü | sade: Planların testleri yazılır, nasıl çalıştığı belgeye eklenir.

## Etki

Hat şablonu (`faktor` tablosu, `kararlar`dan sonra `planlar` aşaması), yeni `yh hat planlar` komutları, `planlar/` dosyaları,
`yh hat maddeler`, `yh kaynak`, `yarim mimari / backend / yapi`, boşluk analizi, `docs/TASARIM.md` (yeni bölüm); testler.
F-0029'a bağlı (evre önerisi); F-0032 buna bağlı (UI/UX planı). Karar K-0145.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40a|MOT-BAS-40a]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40b|MOT-BAS-40b]], [[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40|MOT-BAS-40]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-40c|MOT-BAS-40c]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41a|MOT-BAS-41a]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41b|MOT-BAS-41b]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-41|MOT-BAS-41]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-42a|MOT-BAS-42a]], [[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-42|MOT-BAS-42]]
<!-- /yh:baglar -->
