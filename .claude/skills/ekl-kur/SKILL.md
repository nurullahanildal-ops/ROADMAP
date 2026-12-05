---
name: ekl-kur
description: >
  yol-haritasi deposunda «ekl-kur» iş türü (EKL-KUR-NN kodlu maddeler) için çalışma rehberi: Claude Code eklentisi
  (.claude-plugin/plugin.json, skills/yh, skills/yh-kur, commands/yh*.md), kancalar (hooks/hooks.json, yh_kanca.py,
  kanca.py), kullanıcı düzeyi kurulum (kur_kullanici.py), "projeme kur" keşfi (yh kur --kesif, kesif.py, kod haritası),
  yer imi / kaldığımız yer (yerimi.py), oturum sahipliği (sahiplik.py), devir kartı. Paket `EKL-KUR-` ile başlıyorsa ya da
  bu dosyalara, tests/test_eklenti*.py, test_kanca*.py, test_kur*.py, test_yerimi.py, test_sahiplik.py dosyalarına
  dokunuluyorsa kullan.
---

# ekl-kur: eklenti, kanca ve kurulum işleri

Amaç: eklenti / kanca / kurulum işini ilk denemede kapatmak; kişinin oturumunu hiçbir kancanın bozmaması, kurulumun
kullanıcı klasörünü geri dönülmez değiştirmemesi. Tasarım `docs/TASARIM.md` §12 (CLAUDE.md ↔ skill sözleşmesi) ve §22
(başka projeye kurulum); bütün okunmaz: `grep -n "^## 12\.\|^## 22\.\|^### 22\." docs/TASARIM.md`, en çok 60 satır `sed -n`.
Kos sözleşmesi `skills/yh/reference/kos.md`.

## 1. Yer bul

Büyük dosya bütün okunmaz (`kanca.py` ~860 satır): `grep -n "^def "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| Eklenti paketi, sürüm | `.claude-plugin/plugin.json`, `marketplace.json` | `test_eklenti.py` (`EklentiDosyalariTesti`), `test_eklenti_surum.py` |
| Yetenek kuralları, niyetler | `skills/yh/SKILL.md` + `skills/yh/reference/*.md`, `skills/yh-kur/SKILL.md` | `test_eklenti.py` (SKILL ≤ 6 KB) |
| Kullanıcı komutları | `commands/yh*.md` | `test_eklenti.py`, `grep -l "commands/" tests/` |
| Eklenti kancaları (SessionStart, Stop, UserPromptSubmit, SessionEnd, PreCompact, PreToolUse, PostToolUse) | `hooks/hooks.json` → `hooks/yh_kanca.py` → `motor/yolharitasi/kanca.py` (`main` sözlüğü) | `test_kanca*.py`, `test_eklenti.py` (`KancaTesti`) |
| Kullanıcı düzeyi kurulum, yazma kancası (settings.json), kaldırma, `--ortam` | `kur_kullanici.py` (`kur`, `beklenen`, `uyarla`, `kaldir`, `kurulu_uyarisi`) | `test_kur*.py`, `test_eklenti.py` |
| Keşif (salt okuma), kod haritası, etki | `kesif.py` (`kesif`, `kod_haritasi`), `cli.py` (`kur --kesif [--yarim]`) | `test_eklenti.py` (`KesifTesti`, `SaltOkumaTesti`), `test_kesif_plan.py` |
| Sağlık, uyarla | `saglik.py` | `test_eklenti.py` (`SaglikTesti`) |
| Yer imi, kaldığımız yer, `/yh <ipucu>` seçimi | `yerimi.py` | `test_yerimi.py` |
| Oturum başına tek [/], devralma | `sahiplik.py` | `test_sahiplik.py` |
| Devir kartı `Yaz` satırı | `devir.py`, `skills/yh/reference/devir.md`, TASARIM §9 | `test_devir.py` |

## 2. Değişmez kurallar

- **Kanca oturumu bozmaz.** `kanca.main` her hatayı yutar, 0 döner; yeni olay işlevi de öyle. Çıktı kısa: SessionStart en
  çok 3 satır. Yavaş iş kancada yapılmaz (`timeout` 20 sn); gerekirse arka plana.
- **İki kanca evi var.** Eklenti kancaları `hooks/hooks.json`; yazma kancası ve durum satırı kullanıcının `settings.json`'ına
  `kur_kullanici.py` ile girer. Birini değiştirince öbürünü de düşün; kurulu kopya yeniden kurulmadan değişmez.
- **Keşif salt okuma.** `yh kur --kesif` projeye yazmaz, kod / test çalıştırmaz, ağ kullanmaz; önbellek
  `~/.yolharitasi/onbellek/`. Yeni keşif işlevine "git status önce = sonra" testi yaz.
- **Kurulum geri dönülür.** `kur_kullanici` yazdığını `yh-kurulum.json`'a kaydeder, `--kaldir` öncesine döndürür; var olan
  dosyayı sormadan ezmez (`yaz` atlar). Testte gerçek `~/.claude` kullanılmaz: geçici dizin ver (`cl=`).
- **CLAUDE.md'ye skill kuralı yazılmaz** (§12): kural tek evde; CLAUDE.md'de yalnız işaretli `yh` bloğu.
- **SKILL.md kısa:** `skills/yh/SKILL.md` ≤ 6 KB ve sınıra yakın; ayrıntı `reference/`'a. Önce `wc -c`.

## 3. Madde türüne göre yol

- **Skill / komut / reference işi:** üçü tutarlı. Belgeye yazacağın komut CLI'de var mı `grep -n` ile gör (motorda olmayan
  komut öğütlenmez). Komutta `yh` yer tutucusu `kur_kullanici.uyarla` ile değişir; elle tam yol yazma.
- **Kanca işi:** yeni olay hem `hooks.json`'a hem `kanca.main` sözlüğüne girer; `yh_kanca.py` başlatıcısına dokunma.
  Test stdin'e kanca JSON'u verir, çıktı JSON'unu okur.
- **Kurulum işi:** `beklenen()` neyi kurduğunu söyler; yeni dosya türü eklersen `kaldir` ve `--guncelle` da onu bilmeli.
  Kişinin makinesine gerçek kurulum (`py -3.12 kur_kullanici.py`) kişinin işidir; kanıta "kişi kuracak" yaz.
- **Keşif / kod haritası:** taban dışı dizin, `__init__.py`'siz paket, aynı ad iki kökte: belirsizse kenar çizilmez.
- **Kişi kapılı madde (`kisi:: el`):** gerçek oturum / kurulum denemesi kişinin; onaysız kapatılmaz.

## 4. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>`.
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı.
- Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir (`git diff --stat <yol>`): silme, geri alma,
  stash'leme (K-0141).
- `.claude/` korunan yol, işçiye kapalı: oraya yazılacak dosya taslak olarak geçici klasöre yazılır, kişiye
  `elle_komut.kopyala_komutu` PowerShell komutuyla `yh sor`; dönüşte `dosya_geldi_mi`. Bash komutu (`mkdir -p`, `&&`) verme.
- Yalnız standart kitaplık, Python 3.11+.

## 5. Test

- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.
- Testler tarayıcı sekmesi açmaz (MOT-HRT-45). Kanca / kurulum alt süreci konsolsuz başlarsa pencere açabilir:
  `konsol.py` kuralına uy (`tests/test_konsol.py`).

## 6. Kapanış

`yh bitti <KOD> --kanit "test N/N tests/test_kanca.py · dosya: motor/yolharitasi/kanca.py · ruff/mypy temiz"`.

- `test N/N` gerçek çıktıdaki sayı; eşit değilse yazma.
- `dosya:` yolu depo-göreli, boşluksuz; boşluklu not adı için üst klasörü ver.
- Yapılmayan parça (kurulum, gerçek oturum denemesi) kanıtta "yok / kişi" diye yazılır.
- Commit'lenmemiş iş için SHA yazma; commit sürücünün işi.

## 7. Soru / engel

- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
