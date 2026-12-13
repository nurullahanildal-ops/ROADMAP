---
name: eko-idx
description: >
  yol-haritasi deposunda «eko-idx» iş türü (FAZ 5 bilgi indeksi ve token) için çalışma rehberi: artımlı dosya indeksi,
  import / referans kenarları, sembol indeksi, katmanlı bağlam, okuma ölçümü, tasarruf karşılaştırması.
  Yalnız paket kodu `EKO-IDX-` ile başlıyorsa kullan.
---

# eko-idx: değişim algılayan indeks ve okuma ölçümü

Amaç (F-0077): gereksiz okumayı ölçüp azaltmak. İndeks deterministiktir; vektör veritabanı kararı ancak ölçümle verilir.

## 1. Yer bul

| Konu | Kod | Test (`tests/`) |
|---|---|---|
| İndeks, artımlı tarama, import haritası | `motor/yolharitasi/eko/indeks.py` | `test_eko_indeks.py` |
| Okuma günlüğü ve özeti | `motor/yolharitasi/eko/okuma.py`, `motor/yolharitasi/olcum.py` | `test_eko_okuma.py` |
| Kanca bağlama | `hooks/hooks.json`, `hooks/yh_kanca.py` | `grep -l yh_kanca tests/*.py` |
| Katman kavramı (önce oku) | `motor/yolharitasi/katman.py` | `grep -l katman tests/*.py` |
| Taban ölçüm | `yol-haritasi/rapor/eko-idx-1b-taban.md`, `.json` | yok |

Eko komutları `motor/yolharitasi/cli.py` içinde `a.komut == "eko"` dalında; her alt modül dal içinde içe aktarılır.

## 2. İndeks kuralları

- İçerik saklanmaz, yalnız özet ve ham adlar. İndeks makineye özeldir, git'e girmez.
- Testte `[eko] indeks_koku` geçici klasöre yazılır; yazılmazsa gerçek ortak indeks köküne dosya düşer.
- Boyutu ve mtime'ı aynı, git'e göre değişmemiş dosya açılmaz. Dosyadan türetilen her yeni bilgi `anma` gibi taşınmalı,
  yoksa artımlı taramada kaybolur. Testi: ikinci taramada `Sonuc.okunan` ve tablo içeriği.
- `kenar` her taramada baştan çözülür: hedef eklenince ya da silinince kaynak okunmadan güncellenir.
- Tablo ya da sütun değişirse `SEMA_SURUMU` artar (eski indeks baştan okunur).
- Ayrıştırılamayan, `_SINIR`dan büyük, okunamayan dosya ve junction taramayı durdurmaz; yeni ayrıştırıcı da öyle.
- Yalnız standart kitaplık: JS tarafı düzenli ifadeyle, Python `ast` ile.

## 3. Ölçüm

- Karşılaştırma tabanla aynı yöntem, aynı üç görev ve aynı başlangıç commit'leriyle yapılır (taban raporundaki tablo).
- Ölçülemeyen token tahmin diye yazılır ya da boş bırakılır; gerçek token yalnız `olcum.gercek_token` yöntemiyle.
- Günlük komut ve arama desenini düz saklamaz (gizli değer taşıyabilir); yeni alan eklerken koru.
- Kanca sessizdir ve hiçbir hatada aracı bozmaz; `[eko]` bölümü olmayan projede yazmaz.

## 4. Kanıt

- Kanıtta adı geçen her dosya gerçekten değişmiş olmalı; test dosyası da `dosya:` listesine yazılır.
- Biçim: `test N/N tests.test_eko_indeks · ruff/mypy temiz · dosya: <yol>, <yol>`; ölçüm maddesinde
  `ölçüm: <görev sayısı> oturum, <çağrı> okuma çağrısı, <bayt> bayt`.
