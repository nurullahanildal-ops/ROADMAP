---
tur: fikir
id: F-0070
durum: yerlesti
kaynak: kisi
tarih: 2026-12-05
boyut: M
merdiven: 5
dogrulandi: evet
maddeler: mot-dvr-11, mot-dvr-11a, mot-dvr-11b, mot-dvr-12, mot-dvr-12a, mot-dvr-13, mot-dvr-13a
ilerleme: 7/7
uygulandi: 2026-12-05
---
# F-0070 Devralma analizi tazeliği ve derinlik profili

## Amaç

Yeni oturum analizi baştan yapmaz, eskiyeni bulur; küçük iş 20 adım koşmaz

## Kabul

- Zincir kaydında her adımın HEAD sha'sı ve okuduğu yollar var.
- HEAD ilerleyip değişen dosyalar bir adımın yollarıyla kesişince yalnız o adım bayat olur; devir kartında satır çıkar.
- Adımların yazdığı bilinmeyenler devir kartında ve onay turunda listelenir.
- `yh yarim --hepsi --derinlik hizli|standart|tam` doğru alt kümeyi koşar; SIRA eşleme testi (MOT-BAS-24) profillerle geçer.
- Tam takım + ruff + mypy temiz.

## Boyut gerekçesi

M: üç dal, zincir ve yarim_hepsi çevresinde; yeni modül yok.

## İç tarama

Yönergenin §10 (derinlik ayarı) ve §14 (oturum devamlılığı) bölümleri kodla karşılaştırıldı (2026-12-05, salt okuma).

- Var ve yeterli: adım başına girdi / çıktı / imza / zaman (`zincir.py:105-136`), plan imzası (`hat_plan.py:5-6`), bekleyen sorular (`faktor.py:25`).
- `zincir.py:116-132`: kayıtta HEAD yok; sha yalnız tabanda (`taban.py:141`) ve kurulum anlığında (`bak.py:164`).
- `zincir.py:117-123`, `devir.py:296-315`: bayatlık yalnız adım çıktısı değişince; repo commit farkı bakılmıyor. İlk anlık yenilenmiyor (`bak.py:160-201`).
- Ayrı "bilinmeyen" kaydı yok.
- `yarim_hepsi.py:24,131-133`: 20 adım her durumda koşuyor. Kısmi ölçek yalnız sonradan gelen dal için kısa hat (`hat.py:8-10`).
- Yakın biten madde: MOT-BAS-44 (sürekli güncelleme). Bu kart yarım zincire tazelik ekler.

## Dış tarama

Liste kaynağı: serbest (kişinin yönergesinde adı geçen depolar). Kod indirilmedi.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| gsd-build/get-shit-done | ? | arşiv 2026-06 | ? | Markdown | 2 | ilham | map-codebase `--fast` tek ajan + `--focus`; `--query status / diff / refresh`. liste kaynağı: serbest |
| Fission-AI/OpenSpec | 76.4k | ? | MIT | TypeScript | 1 | ilham | biten değişiklik arşive, kalıcı spec güncellenir; durum sohbette değil repoda. liste kaynağı: serbest |
| yamadashy/repomix | 29.6k | ? | MIT | TypeScript | 1 | ilham | `--token-budget` aşılınca çıkış kodu; derinlik profiline token sınırı fikri. liste kaynağı: serbest |

## Sorgular

- codebase map refresh diff stale analysis
- spec archive session continuity repository artifacts
- token budget repository packing

## Seçilen yol

Kendimiz yazarız: zincir kaydına sha ve yol listesi, `git diff --name-only` ile kesişim, bilinmeyen alanı, `yarim.SIRA` üstünde
profil alt kümeleri. Yeni bağımlılık yok.

## Neden hazırı değil

Tazelik yh'nin kendi zincir kaydına bağlı; dış araçların durum dosyası bu kayıtla eşleşmez. Profil `yarim.SIRA` tek kaynağının alt kümesi olmalı.

## Lisans

Kod alınmadı; yalnız ilham.

## Yapı taslağı

<!-- alan: KAT-ALAN · `- 1 başlık` / `  - 1a alt başlık` · ek: `| sade: …` `| dosyalar: a.py, b/` `| sonra: 1a` `| paralel` (alt maddeler varsayılan sıralı; dallar şerittir) -->

alan: MOT-DVR

- 1 Zincire HEAD | dosyalar: motor/yolharitasi/zincir.py, motor/yolharitasi/yarim_hepsi.py, tests/test_yarim_hepsi.py
  - 1a Kayıt | sade: adım kaydına HEAD sha ve adımın okuduğu yollar yazılır
  - 1b Bayat adım | sade: HEAD farkındaki değişen dosyalar adımın yollarıyla kesişirse adım bayat; devir kartında tek satır | sonra: 1a
- 2 Bilinmeyenler kaydı | sonra: 1 | dosyalar: motor/yolharitasi/zincir.py, motor/yolharitasi/devir.py, tests/test_devir.py
  - 2a Kayıt ve gösterim | sade: adımlar bilinmeyen yazar (deploy yeri, env değeri gibi); devir kartı ve onay turu listeler, cevap karara döner
- 3 Derinlik profili | sonra: 1 | dosyalar: motor/yolharitasi/yarim.py, motor/yolharitasi/yarim_hepsi.py, skills/yh-kur/SKILL.md, tests/test_yarim_hepsi.py
  - 3a Profiller | sade: --derinlik hizli / standart / tam; hızlı keşif, amaç, taban, güvenlik, kod kapısı; öneri keşif boyutundan, seçim onay turunda

## Etki

Oturum kapansa da analiz repodaki kayıttan sürer ve eskiyen kısmı kendisi söyler; küçük işte token harcanmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-11a|MOT-DVR-11a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-11b|MOT-DVR-11b]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-11|MOT-DVR-11]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-12a|MOT-DVR-12a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-12|MOT-DVR-12]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-13a|MOT-DVR-13a]], [[Devralma metodolojisi 2 — Yarım projeyi devralırken önce güvenli tanı, kanıtlı bulgu#^mot-dvr-13|MOT-DVR-13]]
<!-- /yh:baglar -->
