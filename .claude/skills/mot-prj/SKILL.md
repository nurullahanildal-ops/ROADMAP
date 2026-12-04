---
name: mot-prj
description: >
  yol-haritasi deposunda «mot-prj» iş türü (MOT-PRJ-NN kodlu maddeler) için çalışma rehberi: çok proje / bağlı motor
  projeler (F-0062, TASARIM §14 Motorlar): `[[motor]]` ayarı, `yh proje liste|coz`, `yh fikir --motor`, kaynak izi,
  Roadmap motorlar bloğu, eklenti "Bağlı projeler" paneli, hedefte koşu. Paket `MOT-PRJ-` ile başlıyorsa, proje.py /
  ayar.motorlar / fikir.motor_fikir_ac / haritaveri.motorlar / extension.js proje işlevleri ya da tests/test_proje*.py,
  tests/test_eklenti_proje.py dosyalarına dokunuluyorsa kullan.
---

# mot-prj: çok proje (motorlar) işleri

Amaç: çok proje işini ilk denemede kapatmak, hiçbir motor projeye yanlışlıkla yazmamak. Tasarım `docs/TASARIM.md` §14
"Motorlar" paragrafı (yalnız o: `grep -n "Motorlar (F-0062)" docs/TASARIM.md`, 15 satır `sed -n`). Fikir F-0062 `yh goster`
ile; kart cat edilmez. Kos sözleşmesi `skills/yh/reference/kos.md`.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def \|^function "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| `[[motor]] ad / kok / takma` ayarı, `Motor` kaydı, biçim hatası `YhHata` | `motor/yolharitasi/ayar.py` (`motorlar`) | `test_proje.py` |
| Motor durumu (kurulu mu, %, imleç, yarım, soru), `liste`, metinden hedef (`coz`, `coz_satir`, Türkçe ek) | `motor/yolharitasi/proje.py` | `test_proje.py`, `test_proje_yonlendir.py` |
| CLI: `yh proje liste [--json]`, `yh proje coz <metin>`, `yh fikir "…" --motor <ad>` | `motor/yolharitasi/cli.py` (`a.komut == "proje"`, `a.motor`) | `test_proje_yonlendir.py` (`CliTesti`), `test_cli_esleme` |
| Kaynak izi: hedef kartta `geldigi:`, sürücü günlüğünde `motor_fikir` | `fikir.py` (`ac`, `motor_fikir_ac`) | `test_proje_yonlendir.py` (`KaynakIziTesti`) |
| Devir kartı "Motorlara açılan" satırı | `devir.py` (`motorlara_acilan`) | `test_proje_yonlendir.py` |
| Roadmap `yh:motorlar` bloğu, `harita.json` `motorlar` alanı | `gorunum.py` (`motorlar_md`, `_motorlar_yaz`), `haritaveri.py` (`motorlar`) | `test_proje_gorunum.py` |
| Eklenti kenar paneli "Bağlı projeler" | `eklenti/yh-harita/extension.js` (`projeKomutu`, `motorVar`, `projeOzet`, `kenarProjeler`) | `test_eklenti_proje.py` (node ile) |
| Harita.html çizimi | `harita_sayfa.py`, kokpit | `test_harita_sayfa.py` |
| Skill / komut yönlendirmesi | `skills/yh/SKILL.md` kural 11, `commands/yh.md`, `commands/yh-fikir.md` 1a | `test_proje_yonlendir.py`, `grep -l "SKILL.md" tests/` |

## 2. Değişmez kurallar

- **Motora yazılmaz.** Sürücü motorları salt okunur yükler; `liste`, `coz`, görünüm hiçbir motorun dosyasına dokunmaz.
  Tek istisna `motor_fikir_ac` (hedefin haritasına kart); kendine ve salt okunur köke yazmaz. Her yeni işlev için
  "motora yazmaz" testi yaz (motor kökünün dosya listesi / içeriği önce = sonra).
- **Kurulu değilse yazma.** Hedefte `.yolharitasi.toml` yoksa hiçbir şey yazılmaz, `/yh-kur` önerilir.
- **Belirsizde sor.** Birden çok motor geçiyorsa seçenekli soru; tahminle hedef seçilmez.
- **Bozuk ayar durdurmaz.** `[[motor]]` bozuksa `YhHata`; ama harita üretimi (Roadmap, harita.json) durmaz, blok boş kalır.
- **Motor yoksa iz yok.** Ayarda motor yoksa Roadmap'e blok, panele bölüm eklenmez; önceden yazılmış blok yalnız güncellenir.
- **Kopya madde yok.** Sürücü haritası motorun maddelerini kopyalamaz; yalnız özet + motorun Roadmap'ine bağlantı.

## 3. Madde türüne göre yol

- **Motor işlevi (proje.py / fikir.py):** işlevle birlikte CLI bağlantısını da düşün. 2a / 2b CLI'siz kapandı, sonra ayrı
  madde (2d) açılmak zorunda kaldı. Madde dosya listesinde `cli.py` yoksa bağlama; kanıta "CLI yok" yaz ve
  `yh ekle MOT-PRJ "…" --bulundu <KOD> --dosyalar "motor/yolharitasi/cli.py,tests/…"` ile iş aç.
- **Görünüm işi:** Roadmap bloğu `blok_yaz` ile; kişinin blok dışı notu korunur, ikinci üretim bloğu tekrarlamaz.
  Harita.html çizimi ayrı dosya sınırıdır (MOT-PRJ-8); listede yoksa dokunma, iş aç.
- **Eklenti işi:** `extension.js` işlevleri düz JS; test `node -e` ile işlevi çağırır (node yoksa test atlanır, kanıta
  yaz). Ayarda `[[motor]]` yoksa komut çalışmaz. HTML'e giden ad / başlık kaçırılır (`<` testte var).
- **Skill / komut / TASARIM işi:** üçü birlikte tutarlı: SKILL.md kural 11, komut listesi, TASARIM §14 Motorlar. Var
  olmayan komutu belgeye yazma; önce CLI'de olduğunu `grep -n` ile gör.
- **Hedefte koşu (kos):** hedefin kendi kuralları (CLAUDE.md, test komutu) geçerli; sürücünün kuralı hedefe taşınmaz.
- **Gerçek deneme (6a vb.):** `kisi:: onay` taşır; onaysız koşulmaz. Rapor `yol-haritasi/rapor/`.

## 4. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>` (var olanı ezme).
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı.
- Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir (`git diff --stat <yol>`): silme, geri alma,
  stash'leme (K-0141). Senin olmayan satırı kendi işin sanıp kanıta yazma.
- Testte gerçek motor kökü kullanılmaz: `KasaTesti` geçici kökünde sürücü + motor kur (`tests/test_proje.py` örnek).
- `_durum/` dosyaları (`olaylar.jsonl`, `harita.json`) elle düzenlenmez; motor yazar.
- Yalnız standart kitaplık, Python 3.11+.

## 5. Test

- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.
- Yeni test dosyası `tests/test_proje_<konu>.py`; miras sınıfa test ekleme, alt sınıf aç.

## 6. Kapanış

`yh bitti <KOD> --kanit "test N/N tests/test_proje… · dosya: motor/yolharitasi/proje.py · ruff/mypy temiz"`.

- `test N/N` gerçek çıktıdaki sayı; eşit değilse yazma.
- `dosya:` yolu depo-göreli, boşluksuz; boşluklu not adı için üst klasörü ver.
- Yapılmayan parça (CLI, çizim) kanıtta açıkça "yok" diye yazılır ve iş olarak açılır.
- Commit'lenmemiş iş için SHA yazma; commit sürücünün işi.

## 7. Soru / engel

- Korunan yol (`.claude/`, kişinin not gövdesi) işçiye kapalı: `durum: kapanmadı` + neden.
- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
