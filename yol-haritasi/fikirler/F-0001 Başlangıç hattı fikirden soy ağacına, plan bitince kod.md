---
tur: fikir
id: F-0001
durum: yerlesti
kaynak: kisi
tarih: 2026-11-26
boyut: XL
dogrulandi: evet
maddeler: mot-bas-1, mot-bas-1a, mot-bas-1b, mot-bas-1c, mot-bas-1d, mot-bas-1e, mot-bas-1f, mot-bas-1g, mot-bas-1h, mot-bas-1i, mot-bas-1j
ilerleme: 10/10
uygulandi: 2026-11-27
---
# F-0001 Başlangıç hattı: fikirden soy ağacına, plan bitince kod

## Amaç

Yeni ya da yarım projede, kod yazılmadan önce yapılacak her şeyi (skill kontrolü, benzer yazılım, indirmeler, ana dallar, kararlar,
dosya düzeni) Claude sırayla sorarak kurar; plan bitince kod başlar. Kişinin notu (2026-11-26): fikir → find-skills ile ön skill
kontrolü → benzer var mı / alınabilir mi (sorgulama beyni) → tersine mühendislik önerisi onaya (fikir otomasyonu) → indirilecekler
sorulur, indirilir → ana fikir soy ağacına (Obsidian + Canvas): UI/UX-Brandkit (tasarım dili sorulur, gerekirse örnek için prompt),
Backend, altyapı / dil kararları önerilerle, projeye göre diğer ana dallar → alt dallar → maddeler sırayla → dosya düzeni çekirdeği →
sonra kod.

## Kabul

- Boş bir örnek projede tek komutla hat baştan sona yürür; her aşama kişiye soru turu olarak gelir, cevaplar `yh karar` olur.
- Plan aşamaları bitmeden kod maddesi `yh basla` ile başlamaz (kod kapısı, testle).
- Ana dallar `Harita.canvas` soy ağacında görünür; alt dallar ve maddeler sırayla açılır.
- Yarım projede (projeme kur) keşif var olanı bulur, yalnız eksik dalları sorar (K-0006).
- İndirme, kurulum, tersine mühendislik her zaman kişiye sorulur; onaysız ağdan dosya inmez.

## Boyut gerekçesi

XL (K-0004): motor (aşama durumu + kod kapısı), skill akışı, şablonlar (ana dal setleri), Canvas, keşif (§22) ve dış araç (`npx skills`)
bir arada; birden çok oturum.

## İç tarama

- `yh sor benzer`: haritada benzer kayıt yok.
- Var olan parçalar (yeniden yazılmaz, bağlanır): `yh init` + `sablonlar/yazilim` (§3), `Harita.canvas` soy ağacı (§11.3), fikir
  merdiveni + GitHub doğrulaması (§21), `yh kur --kesif` (§22), tek promptla kurulum (§24), süzgeç `--konu fikir` (EKL-KUR-1i).
- Bu makinede kurulu: `find-skills` skill'i (vercel-labs, `npx skills find`), superpowers `brainstorming` / `writing-plans`.
- Yayın: YAY-HER-1 (herkese açık sürüm) bu hattan sonra gelir (K-0005); ayrı GitHub reposu önce özel (K-0007).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| github/spec-kit | 151460 | 2026-11-25 | MIT | Python | 2 | ilham | constitution → specify → plan → tasks; `assess` uzantısı fikri go / kill ile değerlendirir; Türkçe + Obsidian yok |
| gotalab/cc-sdd | 3781 | 2026-10-22 | MIT | TypeScript | 2 | ilham | Kiro tarzı discovery → requirements → design (File Structure Plan) → tasks; steering yarım proje için |
| bmad-code-org/BMAD-METHOD | 55778 | 2026-11-26 | MIT | Python | 2 | ilham | analist / PM / mimar / UX rolleri; ana dal fikri (UX, mimari); marka adı ticari marka |
| obra/superpowers | 327114 | 2026-11-26 | MIT | Shell | 2 | kullan | brainstorming + writing-plans skill'leri kuruluysa soru turunda çağrılır; bağımlılık değil |
| vercel-labs/skills | 40981 | 2026-11-17 | MIT | TypeScript | 3 | kullan | `npx skills find <sorgu>` ön skill kontrolü; kurma (`add`) kişiye sorulur |
| eyaltoledano/claude-task-master | 28553 | 2026-04-28 | MIT + Commons Clause | JavaScript | 1 | reddet | PRD → görev; Commons Clause açık kaynak değil, kod alınmaz |
| Pimzino/claude-code-spec-workflow | 3851 | 2025-09-07 | MIT | TypeScript | 1 | reddet | requirements → design → tasks; 2025'ten beri güncellenmiyor |
| obsidianmd/jsoncanvas | 3978 | 2026-07-24 | MIT | JavaScript | 3 | kullan | `.canvas` biçim belgesi; `Harita.canvas` zaten bu biçimde |

## Sorgular

- GitHub API (`gh api repos/<sahip>/<ad>`): yıldız, son push, lisans, dil; README'ler `gh api …/readme` (kod indirilmedi).
- Konu: "spec driven development claude code", "project kickoff planning skill", "find skills cli", "json canvas".

## Seçilen yol

Kendi hattımız, hazırları çağırarak: aşamalar ve kod kapısı yh motorunda; ön skill kontrolü `npx skills find` (vercel-labs/skills);
soru turunda kuruluysa superpowers brainstorming; soy ağacı mevcut `Harita.canvas` (JSON Canvas); spec-kit / cc-sdd / BMAD'den yalnız
aşama sırası ve ana dal fikri (ilham). Tersine mühendislik önerisi: kapalı benzer Kiro (Amazon), ama açık uyarlaması (cc-sdd) olduğu
için gerek yok; kişiye bilgi olarak sunulur.

## Neden hazırı değil

spec-kit / cc-sdd / BMAD kod odaklı özellik akışı kurar; yh haritası (kategori › alan › madde, kanıtla bitti, süzgeç, Obsidian
Canvas, Türkçe, devir kartı) ile çalışmaz ve kendi dosya düzenlerini dayatır. İkisini birden kurmak çift kaynak olur (§2 tek kaynak).

## Lisans

Kullanılanlar MIT (vercel-labs/skills, superpowers, jsoncanvas) ve bağımlılık olarak değil, kuruluysa çağrılır; kod kopyalanmaz.
BMAD adı ticari marka: belgede yalnız kaynak olarak anılır. GitHub BMAD ve task-master lisansını NOASSERTION gösterir; lisanslar
LICENSE / README dosyasından okundu (BMAD: MIT; task-master: MIT + Commons Clause).

## Yapı taslağı

alan: MOT-BAS
- 1 Y8b Başlangıç hattı: fikirden soy ağacına, plan bitince kod (F-0001)
  - 1a Aşama durumu + kod kapısı: fikir → skill → benzer → indirme → ana dallar → kararlar → alt dallar / maddeler → dosya düzeni → kod; plan bitmeden kod maddesi başlamaz (test)
  - 1b Ön skill kontrolü: kurulu skill taraması + `npx skills find`; aday listesi, kurma kişiye sorulur
  - 1c Benzer yazılım: fikir merdiveni (§21) projenin ana fikrine; kapalı benzerde tersine mühendislik önerisi onaya
  - 1d İndirme listesi: gereken dosya / paket / model sorulur, onayla indirilir, yeri `yh yer`
  - 1e Ana dallar: şablona göre öneri (UI/UX-Brandkit, Backend, Altyapı ve dil, …; Claude projeye göre ekler), kişi onayı, alan notları
  - 1f Kararlar önerilerle: dil, altyapı, tasarım dili (brandkit yoksa örnek üretmek için prompt) → `yh karar`
  - 1g Alt dallar ve maddeler sırayla; `Harita.canvas` soy ağacı + Obsidian kasası açılır
  - 1h Dosya düzeni çekirdeği: klasör iskeleti + CLAUDE.md taslağı (onaylı yazım, §12)
  - 1i Yarım proje modu: keşif (§22) var olanı bulur, yalnız eksik dalları sorar (K-0006)
  - 1j Uçtan uca deneme: boş örnek projede hat baştan sona, kod kapısı testle

## Etki

- Yeni alan MOT-BAS; YAY-HER-1 (herkese açık sürüm) buna bağlanır (K-0005).
- YAY-HER-1'e ek: ayrı GitHub reposu, claude-vscode kullanıcı düzeyi genel kurulum, önce özel sonra açık (K-0007).
- TASARIM'a yeni bölüm (§25 başlangıç hattı) 1a ile birlikte yazılır.

## Ek (kişi, 2026-11-26)

- Yarım proje sırası (MOT-BAS-2a..2i; 1i bunun içine bölündü): bak / amaç / taban / ağaca dök / boşluk / ayıkla / sıra / dal kapısı /
  deneme. Temel fark: yeni projede her şey sorulur, yarım projede cevap çoğunlukla koddadır; önce çıkarılır, yalnız boşluk sorulur.
- Boşluk kontrolünde eklenen aşamalar: 1k amaç + kapsam dışı + kilometre taşları (ilk aşama), 1l test stratejisi + bitti tanımı,
  1m hesap / maliyet / gizli bilgi / lisans, 1n risk + deneme (spike), 1o plan kapanışı (kod kapısını açar), 1p sonradan gelen ana dal.
- Fazlı plan promptu: motorda yalnız dosya tabanlı `ayir` bağdaştırıcısı var; sohbetteki fazlı promptu ayıran otomasyon yok
  (MOT-BAS-3, kişi kararı bekliyor).

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-2|MOT-BAS-2]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1a|MOT-BAS-1a]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1b|MOT-BAS-1b]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1c|MOT-BAS-1c]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1d|MOT-BAS-1d]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1e|MOT-BAS-1e]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1f|MOT-BAS-1f]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1g|MOT-BAS-1g]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1h|MOT-BAS-1h]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1i|MOT-BAS-1i]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1j|MOT-BAS-1j]], [[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-1|MOT-BAS-1]], [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1a|YAY-HER-1a]]
<!-- /yh:baglar -->
