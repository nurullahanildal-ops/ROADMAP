---
name: mot-bey
description: >
  yol-haritasi deposunda «mot-bey» iş türü (MOT-BEY-NN kodlu maddeler) için çalışma rehberi: sorgulama beyni
  (beyin.py), devir kartı (devir.py), dosya yeri izleyicisi (yerimi.py), fikir hattı (fikir.py) ve
  brandkit devir (brandkit_devir.py). Paket `MOT-BEY-` ile başlıyorsa ya da beyin, devir, fikir, yerimi
  modüllerine dokunuluyorsa kullan.
---

# mot-bey: beyin, devir, fikir hattı ve dosya yeri işleri

Amaç: `yh sor`, `yh devir`, `yh fikir`, `yh yer` komutlarının ve arka planındaki motorun doğru çalışmasını sağlamak.
Kos sözleşmesi `skills/yh/reference/kos.md`.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def "` ile işlevi bul, en çok 60 satır `sed -n`. Hepsi `motor/yolharitasi/` altında.

| Konu | Kod | Test |
|---|---|---|
| Niyet tespiti, kaldığımız yer, sıradaki iş, ne bitti, sorun özeti, `yh sor` | `beyin.py` | `tests/test_beyin.py`, `tests/test_eklenti_beyin.py` |
| Devir kartı, bağlam ölçümü, tazelik, efor, kilometre yüzdesi | `devir.py` | `tests/test_devir.py`, `tests/test_devir_tazelik.py`, `tests/test_devir_kurtarma_9b.py`, `tests/test_arayuz_devir_72d.py`, `tests/test_devir_yolda_132.py` |
| Fikir hattı: kart, araştırma, doğrulama, yerleştirme, taslak | `fikir.py` | `tests/test_fikir.py`, `tests/test_fikir_taslak_110.py`, `tests/test_fikir_yeni_alan.py`, `tests/test_sorgu_fikir_f55.py` |
| Dosya yeri izleyicisi (`yh yer`, geçici yer imi) | `yerimi.py` | `tests/test_yerimi.py`, `tests/test_harita_yerlesim.py`, `tests/test_gizlilik_gecici_yerimi_153.py` |
| Brandkit devir skill'i, CSS kontrast, DTCG | `brandkit_devir.py` | `tests/test_brandkit_devir.py` |

Tasarım: `docs/TASARIM.md` §8 (sor), §9 (devir), §10 (yer/yayinla), §21 (fikir hattı).
Yalnız gereken bölümü oku: `grep -n "^## 8\|^## 9\|^## 10\|^## 21" docs/TASARIM.md`.

## 2. Madde türüne göre yol

- **`yh sor` / beyin davranışı:** `beyin.sor` → `niyet_bul` → ilgili işlev zinciri. Yeni niyet ekliyorsan
  `niyet_bul` eşleşme tablosunu ve `beyin.sor` yönlendirmesini aynı maddede güncelle.
- **Devir kartı (`yh devir`):** `devir.kart` tüm satırları `kayitli_satirlar`'dan çeker. Yeni satır türü
  eklenirse `kayitli_satirlar` + `kart` birlikte değişir; eski `_durum/devir.md` kırılmamalı.
- **Bağlam ölçümü:** `baglam_kullanim` / `baglam_token` transcript dosyasını okur; model penceresi
  `pencere` işlevinden gelir. Gerçek transcript yoksa testte geçici dosya kullan.
- **Fikir hattı (`yh fikir`):** `fikir.ac` → `arastir` → `dogrula` → `yerlestir` akışı. Taslak
  `fikir.taslak_oku` ile ayrıştırılır; alt maddesiz taslak `dogrula` tarafından reddedilir (§21 kuralı).
  GitHub doğrulaması `fikir.github_getir` ile; ağ çağrısı yalnız `--ag` bayrağıyla ya da testte taklit
  (mock) edilerek koşulur.
- **Dosya yeri izleyicisi (`yh yer`):** `yerimi.guncelle` çalışan oturumun geçici yer imini yazar;
  `yerimi.sec` en güncel kaydı seçer. Geçici yer imi (`gecici_mi`) gerçek kasaya yazılmaz; test için
  geçici dizin kullan.
- **Çözüm: …** (sorundan doğan): `karar::` alanındaki seçeneği yap, yeniden sorma.
- **Korunan yol (`.claude/`, `CLAUDE.md`):** işçi yazamaz; `durum: kapanmadı` + neden dön.

## 3. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>` (var olanı ezme).
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı.
- `_durum/devir.md` ve `_durum/yerimi.jsonl` elle düzenlenmez; motor yazar.
- Kişinin Obsidian not gövdesine kod dokunmaz.
- Yalnız standart kitaplık, Python 3.11+.
- `beyin.sor` doğrudan ağ ya da model çağrısı yapmaz; testlerde gerçek model gerekmez.
- Fikir GitHub doğrulaması (`fikir.github_getir`) ağ çağrısı yapar: testte `Getirici` parametresiyle
  taklit et (`dogrula(ayar, fid, getir=sahte_getirici)`).

## 4. Test

- Paketteki `test` satırı + dokunduğun modülü anan testleri: `grep -lE "\b<modül>\b" tests/test_*.py`.
- `beyin`, `devir`, `fikir`, `yerimi` çok yerde içe aktarılır; yalnız kendi test dosyası yetmez.
- Tam takımı koşuda sürücü koşar. `uvx ruff check .` temiz olmalı.
- mypy: `uvx --python 3.12 mypy motor`; Uygulama Denetimi engellerse
  `uvx --python 3.12 --from mypy python -m mypy motor`; o da koşmazsa kanıta "koşulamadı" diye yaz.
- Geçici deneme projesi gerçek kasaya ve gerçek yer imi dosyasına yazmaz; testte `tmp_path` kullan.

## 5. Kapanış

`yh bitti <KOD> --kanit "test N/N · dosya: <boşluksuz yol> · ruff temiz"`.

- `test N/N` gerçek çıktıdaki sayı; eşit değilse yazma.
- `dosya:` yolu depo-göreli, boşluksuz; boşluklu not adı için üst klasörü ver.
- Commit'lenmemiş iş için SHA yazma; commit sürücünün işidir.

## 6. Soru / engel

- Korunan yol (`.claude/`, kişinin not gövdesi) işçiye kapalı: `durum: kapanmadı` + neden.
- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
