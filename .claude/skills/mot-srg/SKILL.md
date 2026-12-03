---
name: mot-srg
description: >
  yol-haritasi deposunda «mot-srg» iş türü (MOT-SRG-NN kodlu maddeler) için çalışma rehberi: `yh sorgula` motoru
  (tara, yarim, paket, bulgu, uygula, durum, --taze), sorgu düzeltme maddeleri, teşhis özeti ve sorgu tetikleri.
  Paket `MOT-SRG-` ile başlıyorsa, sorgu*.py / bulgular.py / teshis.py ya da tests/test_sorgu*.py dosyalarına
  dokunuluyorsa ya da bulgu, geçiş (A–J), kanıt süzgeci, "alıntılanan kaynak satır değişmedi" reddi konusu varsa kullan.
---

# mot-srg: sorgu motoru işleri

Amaç: sorgu işini ilk denemede, reddedilmeden kapatmak. Kullanıcı belgesi `skills/yh/reference/sorgula.md`; tasarım
`docs/TASARIM.md` §27 (yalnız o bölüm, `grep -n "^## 27"`). Kos sözleşmesi `skills/yh/reference/kos.md`.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| Komut girişi, kayıt (`_durum/sorgu.json`), KRİTİK durması, tetik önerisi | `motor/yolharitasi/sorgu.py` | `test_sorgu.py`, `test_sorgu_tetik.py` |
| Motor taraması, geçiş A–J (`gecis_a` … `gecis_j`), en çok 50 bulgu | `sorgu_tara.py` | `test_sorgu_tara*.py` |
| Anlam paketi (≤ 4 KB), ajan istemi, kanıt süzgeci (`kanit_gecerli`, `suz`) | `sorgu_paket.py` | `test_sorgu_paket.py` |
| Cevap, soru puanı, düzeltme maddesi, alan seçimi (`yedek_alan`), kapanış engeli | `sorgu_uygula.py` | `test_sorgu_uygula.py`, `test_sorgu_birlestir_74.py` |
| Yarım proje merceği | `sorgu_yarim.py` | `test_sorgu_yarim.py` |
| Bağlamsız gözden geçirme (`--taze`), rubrikler `skills/yh/reference/rubrik/` | `sorgu_taze.py` | `test_sorgu_taze.py` |
| Bulgu kayıt yardımcıları | `bulgular.py` | `grep -l bulgular tests/` |
| Teşhis özeti (olay günlüğü, jetonsuz) | `teshis.py` | `grep -l teshis tests/` |

## 2. Madde türüne göre yol

- **Yeni geçiş / tarama kuralı:** `gecis_x` ekle, `tara` listesine bağla; her bulgu `dosya:satır` kanıtı taşır
  (kanıtsız bulgu düşer). Sayı sınırı (50) ve taşan sayısı korunur. Belgedeki geçiş listesini (`sorgula.md`
  tablo satırı) aynı işte güncelle; yoksa geçiş C / J kendi belgemizi yanıltıcı diye yakalar.
- **Sorgu düzeltme maddesi** (`bulundu::` + `alinti::` taşır, "Sorgu düzeltmesi: …"): iş kaynağı düzeltmektir.
  Alıntılanan satır aynen duruyor ve bulgu son taramada hâlâ bu maddeye bağlıysa `yh bitti` reddeder
  (`kapanis_engeli`, K-0202). Sıra: kaynağı düzelt → `yh sorgula tara` → bulgu düştü mü bak → kapat.
  Bulgu yanlışsa kaynağa dokunma; `yh sorgula uygula --cevap "S-xxxx=koru"` ile cevapla, sonra tara.
- **Cevap / karar akışı:** cevapsız karar yazılmaz; cevap `kisi` kaynaklı karar olur. Karar adı özetten kurulur:
  K-xxxx / madde kodu silinip kırık ad çıkmasın (MOT-SRG-3).
- **Belge işi:** `sorgula.md` kısa tablo; ayrıntı TASARIM §27. İkisi çelişmesin; "henüz yok / var" durum sütununu
  koda göre yaz (MOT-SRG-4).

## 3. Kod yazarken

- Kaynak değişikliği Edit aracıyla; yeni dosyadan önce `git ls-files <yol>` (var olanı ezme).
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı.
- Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir (`git diff --stat <yol>`): silme, geri alma,
  stash'leme (K-0141).
- Tarama jeton harcamaz: geçişler yalnız dosya / harita okur, ağ ve model çağrısı yok.
- `_durum/` dosyaları (`sorgu.json`, `olaylar.jsonl`) elle düzenlenmez; motor yazar. Testte geçici kök kur.
- Kişinin Obsidian not gövdesine kod dokunmaz; mekanik yama yalnız `yh` bloklarına / bağlara.
- Yalnız standart kitaplık, Python 3.11+.

## 4. Test

- Madde testi `tests/test_sorgu_<konu>[_NN].py` ya da `tests/test_<konu>_<NN>.py`; miras sınıfa test ekleme, alt sınıf aç.
- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.

## 5. Kapanış

`yh bitti <KOD> --kanit "test N/N tests/… · dosya: motor/yolharitasi/… · ruff/mypy temiz"`.

- `test N/N` gerçek çıktıdaki sayı; eşit değilse yazma.
- `dosya:` yolu depo-göreli, boşluksuz; boşluklu not adı için üst klasörü ver.
- Commit'lenmemiş iş için SHA yazma; commit sürücünün işi.
- Düzeltme maddesinde kanıta tarama sonucunu ekle (ör. `ölçüm bulgu S-xxxx son taramada yok`).

## 6. Soru / engel

- Korunan yol (`.claude/`, kişinin not gövdesi) işçiye kapalı: `durum: kapanmadı` + neden.
- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
