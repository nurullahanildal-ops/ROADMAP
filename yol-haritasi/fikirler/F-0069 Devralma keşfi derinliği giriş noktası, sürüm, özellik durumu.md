---
tur: fikir
id: F-0069
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: L
merdiven: 5
dogrulandi: evet
maddeler: mot-dvr-6, mot-dvr-6a, mot-dvr-6b, mot-dvr-7, mot-dvr-7a, mot-dvr-7b, mot-dvr-7c, mot-dvr-8, mot-dvr-8a, mot-dvr-9, mot-dvr-9a, mot-dvr-10, mot-dvr-10a
ilerleme: 13/13
uygulandi: 2026-12-05
---
# F-0069 Devralma keşfi derinliği: giriş noktası, sürüm, özellik durumu, işletim riski

## Amaç

Keşif projeyi dosya adından değil giriş noktası, sürüm, özellik durumu ve işletim riskiyle tanır

## Kabul

- `yh kur --kesif --yarim` Git satırında submodule, LFS, `index.lock` ve yabancı worktree / oturum görünür.
- `.planning/`, `openspec/`, `specs/`, `.kiro/` ve 2. derinlikteki ROADMAP / TODO plan dosyası olarak bulunur.
- Envanterde giriş noktaları, çatı sürümleri, lockfile ve env adları (değer değil) var.
- İşletim riski ve DB (şema, migration, yedek) eksikleri bulgu olur.
- Özellik başına sınıf: doğrulandı / kısmi / yalnız UI / yalnız backend / sahte veri / bozuk / yapılmamış / eskimiş / belirsiz; kanıtsız = belirsiz.
- graphify-out varken mimari bulgu boşalmaz.
- Tam takım + ruff + mypy temiz.

## Boyut gerekçesi

L: beş dal, altı modül (kesif, kur_git, katman, backend, amac, mimari) ve bitiş kartı; her dal kendi örnek repo testini ister.

## İç tarama

Yönergenin §5A–C ve §7 (operasyonel devamlılık, veritabanı) bölümleri kodla karşılaştırıldı (2026-12-05, salt okuma).

- Var ve yeterli: git kökü, dal, önde / geride, commit'siz ve izlenmeyen dosya, stash (`kur_git.py:24-36`, `kesif.py:289`).
- Submodule yalnız güvenlik taramasında dışlama için (`guvenlik_paket.py:106`); Git LFS hiç yok.
- Başka oturum yalnız kurulumdan sonra yh'nin kendi oturumlarında (`sahiplik.py:172`); keşifte `index.lock` yok.
- `kesif.py:26-27,304-311`, `bak.py:21-23`: ROADMAP / TODO / STATE / JOURNAL var; `.planning/`, `openspec/`, `specs/` yok, yalnız kök aranıyor.
- `kesif.py:28`, `amac.py:31`: AGENTS.md yalnız varlık ve ilk paragraf.
- `katman.py:156-189`: bağımlılık adı var, sürüm ve lockfile yok. Giriş noktası yalnız belgede (TASARIM §22.2), kod içe aktarma sayısıyla seçiyor.
- `backend.py:94,413-423`: yalnız "ORM var, migration yok"; şema, yedek, geri yükleme yok. İşletim riski (log, izleme, deploy, rollback, yedek) raporlanmıyor (`backend.py:477-490` yalnız yutulan except).
- `amac.py:10-13,470`: dört küme var (istenmiş-izsiz, bitti-izsiz, açık-izli, istenmemiş); iz yalnız commit konusu ve yol eşleşmesi, özellik durum sınıfı yok.
- `kesif.py:173-176`, `mimari.py:69,124`: graphify-out varsa `moduller={}`, mimari analiz sessizce boşalıyor. HATA.
- Yakın biten maddeler: MOT-BAS-2a/2b (keşif, amaç), MOT-BAS-10a-d (mimari, backend, yapı, bulgular). Bu kart onları derinleştirir.

## Dış tarama

Liste kaynağı: serbest (kişinin yönergesinde adı geçen depolar). Kod indirilmedi.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| gsd-build/get-shit-done | ? | arşiv 2026-06 | ? | Markdown | 2 | ilham | map-codebase: 4 eşleyici (tech, arch, quality, concerns), 7 belge `.planning/codebase/`. liste kaynağı: serbest |
| Fission-AI/OpenSpec | 76.4k | ? | MIT | TypeScript | 2 | ilham | `openspec/specs/` + `changes/` plan dosyası olarak tanınsın. liste kaynağı: serbest |
| github/spec-kit | ? | ? | ? | Python | 1 | ilham | `specs/` klasörü plan dosyası olarak tanınsın. liste kaynağı: serbest |
| anthropics/claude-plugins-official | ? | ? | ? | Markdown | 2 | ilham | code-explorer: giriş noktası, çağrı akışı, dosya:satır çıktısı. liste kaynağı: serbest |
| yamadashy/repomix | 29.6k | ? | MIT | TypeScript | 0 | reddet | tüm repoyu paketler; yh seçici okur, token bütçesi ayrı. liste kaynağı: serbest |

## Sorgular

- map codebase parallel agents stack architecture concerns documents
- openspec specs changes archive folder
- feature-dev code-explorer entry points call flow

## Seçilen yol

Kendimiz yazarız: var olan keşif, katman, backend, amac ve mimari modüllerine ek satır ve sınıf; GSD'nin yedi belgesi yerine
bitiş kartında tek "devralma raporu" bölümü. Yeni bağımlılık yok.

## Neden hazırı değil

GSD bir istem kümesi (ve arşivlendi); belgeleri ajan yazar, kanıtı motor denetlemez. yh'nin keşfi stdlib ile kanıtlı satır üretir ve
sonucu haritaya madde olarak bağlar; dış istem kümesi bu sözleşmeye girmez.

## Lisans

Kod alınmadı; yalnız ilham.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-DVR

- 1 Çalışma alanı girişi | dosyalar: motor/yolharitasi/kesif.py, motor/yolharitasi/kur_git.py, motor/yolharitasi/bak.py, tests/test_kur_git.py
  - 1a Git satırı | sade: submodule, LFS, index.lock, yabancı worktree ve başka oturum keşif Git satırına girer
  - 1b Plan dosyaları | sade: .planning/, openspec/, specs/, .kiro/ ve 2. derinlikte ROADMAP / TODO bulunur; AGENTS.md tam özetlenir | sonra: 1a
- 2 Teknik envanter | dosyalar: motor/yolharitasi/katman.py, motor/yolharitasi/backend.py, tests/test_backend.py
  - 2a Giriş ve sürüm | sade: main / bin / scripts, __main__, Dockerfile CMD; çatı sürümü, lockfile, env adları (değer yazılmaz)
  - 2b İşletim riski | sade: log, hata izleme, CI, deploy, rollback, yedek, sürüm etiketi; eksikler tek işletim riski bulgusu | sonra: 2a
  - 2c Veritabanı | sade: şema dosyası, migration zinciri, yedek / geri yükleme betiği; yoksa bulgu | sonra: 2b
- 3 Özellik durum sınıfları | sonra: 2 | dosyalar: motor/yolharitasi/amac.py, motor/yolharitasi/bosluk.py, tests/test_amac.py
  - 3a Dokuz sınıf | sade: dört küme doğrulandı / kısmi / yalnız UI / yalnız backend / sahte veri / bozuk / yapılmamış / eskimiş / belirsiz sınıflarına ayrılır; kanıt taban testi, rota ve UI eşleşmesi, mock işareti; kanıtsız belirsiz
- 4 graphify boşalma hatası | paralel | dosyalar: motor/yolharitasi/mimari.py, motor/yolharitasi/kesif.py, tests/test_mimari.py
  - 4a Kendi ağımız | sade: graphify-out varken de içe aktarma ağı kurulur, graphify yalnız ek; graf son commit'ten eskiyse uyarı
- 5 Devralma raporu | sonra: 1, 2, 3 | dosyalar: motor/yolharitasi/bitis.py, skills/yh-kur/SKILL.md, tests/test_bitis.py
  - 5a Bitiş bölümü | sade: bitiş kartına tek bölüm: yığın, giriş noktaları, özellik sınıfları, işletim riski, bilinmeyenler

## Etki

Devralmada "projeyi tanımadan kod yazma" ilkesini keşfin kendisine bağlar; ilk planı dosya adından değil kanıtlı envanterden kurar.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-10a|MOT-DVR-10a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-10|MOT-DVR-10]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-6a|MOT-DVR-6a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-6b|MOT-DVR-6b]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-6|MOT-DVR-6]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-7a|MOT-DVR-7a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-7b|MOT-DVR-7b]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-7c|MOT-DVR-7c]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-7|MOT-DVR-7]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-8a|MOT-DVR-8a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-8|MOT-DVR-8]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-9a|MOT-DVR-9a]], [[Devralma metodolojisi — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-9|MOT-DVR-9]]
<!-- /yh:baglar -->
