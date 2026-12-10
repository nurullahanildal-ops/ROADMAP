---
name: eko-dsk
description: >
  EKO-DSK- kodlu maddeler için çalışma rehberi. Paket EKO-DSK- ile başlıyorsa kullan:
  manifest, hash doğrulamalı kopya, karantina ve geri alma, onaylı taşıma dalgaları,
  C:\VAREZ-SIRKET\ düzeni, envanter ve sınıflama, harita geçişi.
---

# eko-dsk: C diski ve fiziksel düzen işleri

Tasarım: TASARIM §32 (Çalışma merkezi, C diski). Yalnız işin gerektirdiği alt bölüm okunur:
`grep -n "VAREZ-SIRKET\|C diski" docs/TASARIM.md`, sonra en çok 60 satır `sed -n`.

## 1. Dosya haritası

| Konu | Kod | Test |
|---|---|---|
| Manifest, kopya, karantina, geri alma | `motor/yolharitasi/eko/tasima.py` | `tests/test_eko_tasima.py` |
| Mutlak yol / etki sorgusu | `motor/yolharitasi/eko/etki.py` | `tests/test_eko_etki*.py` |
| Kalıntı denetimi | `motor/yolharitasi/eko/kalinti.py` | `tests/test_eko_kalinti*.py` |
| Çalışma merkezi belgesi | `docs/TASARIM.md` §32 | — |

Büyük dosya bütün okunmaz: `grep -n "^def \|^class "` ile işlevi bul, en çok 60 satır.
Test dosyası adı emin değilse: `ls tests | grep eko`.

## 2. Değişmez kurallar

- **Sıra (§32):** yedek → doğrula → robocopy → hash → yol düzelt → çalıştır → test → git log eşit. Silme her zaman ayrı kişi onayı; atlanmaz.
- **Orijinal korunur.** Kaynak, kopya doğrulanmadan silinmez ya da taşınmaz; silme yerine karantina, geri alma yolu hep açık.
- **Bağlantı kapısı.** Junction / symlink bulunursa dur, kişiye sor (`BaglantiBulundu`); sessizce izleme.
- **Git geçmişi korunur.** Depo taşınırken `.git` ve kirli ağaç durumu manifestte yazılır; kirli ağaçta risk işareti.
- **Onay kişiden.** Gerçek taşıma, silme ve temizlik kişi onayı ister (`yh sor`); işçi gerçek dosya taşımaz.
  Kod kuru modda ve geçici dizinlerde test edilir.
- **Sabit yok (K-0403).** Makine adı, adres, port, kişisel yol koda yazılmaz; ayardan okunur. Eko kodu isteğe bağlıdır,
  eko olmadan motor çalışır.
- **Uzun yol.** Windows'ta `_uzun` ile `\?\` öneki; yol işlerinde bunu kullan.
- **Çalışma merkezi git deposu değildir** (K-0327): kökünde `.git` olmaz.

## 3. Madde türüne göre yol

- **Motor işi (manifest, kopya, karantina):** önce `grep -n "^def " tasima.py`; mevcut işlevi genişlet, ikinci yol açma.
  Test geçici dizinde (`tempfile`); gerçek `C:\` yolu yazılmaz.
- **Envanter / sınıflama:** yalnız okur; ölçüm gerçek çıktıdan, sayı uydurulmaz. `makine:: ana` işaretliyse yalnız masaüstünde koşar.
- **Harita geçişi:** önce plan (kuru), sonra onaylı geçiş; geçişten önce harita yedeği.
- **Taşıma dalgası:** sırayla (küçük depolar → motor → ROADMAP); her dalga öncesi mutlak yol etkisi (`etki.py`) bakılır.
- **Eski kaynak temizliği:** yalnız onaylı liste; liste dışı hiçbir şey silinmez.
- **Belge işi:** TASARIM §32 içinde kal; başka bölümün sırasını değiştirme.

## 4. Kod yazarken

- Yeni dosyadan önce `git ls-files <yol>`; değişiklik Edit ile.
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı.
- Dokunacağın dosyada başka oturumun commit'siz değişikliği olabilir (`git diff --stat <yol>`).

## 5. Kapanış

Test: `py -3.12 -m unittest tests.test_eko_tasima -q 2>&1 | tail -20`; ayrıca `uvx ruff check .` ve
`uvx --python 3.12 mypy motor`.
`yh bitti <KOD> --kanit "test N/N tests/test_eko_tasima.py · ruff/mypy temiz"` — `N/N` gerçek sayı.
Gerçek taşıma / silme yapılmadıysa kanıtta "kişi onaylayacak" yaz.
