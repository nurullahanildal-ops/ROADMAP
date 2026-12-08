---
name: eko-ktl
description: >
  yol-haritasi deposunda «eko-ktl» iş türü (FAZ 2 laptop katılım kapısı) için çalışma rehberi: ikinci makinenin ortak
  depoya ve görev ağacına bağlanması, katılım devir kartı, kabul kapısı, elle / SSH adımları, kanıt biçimi.
  Yalnız paket kodu `EKO-KTL-` ile başlıyorsa kullan.
---

# eko-ktl: laptop katılım kapısı işleri

Amaç (F-0074): ikinci bilgisayar aynı ortak depodan ve aynı görev ağacından çalışır; kapı geçmeden paralel geliştirme
başlamaz.

## 1. Başlamadan: bu adımı kim yapabilir

Bu türün maddelerinde çoğu kez kod hazır, kalan adım öteki makinede ya da ağda. Önce maddeyi ikiye ayır:

| Adım | Kim |
|---|---|
| Kod, yerel test (çıplak depo + iki klon), kart / rapor metni | işçi |
| SSH ile laptop, Gitea'da depo, push / fetch, `~/.ssh`, `yh eko kapi <makine>` gerçek koşu | ana oturum (kişi onayıyla) ya da kişi |

- Maddede `karar::` ya da `oturum:: elle` varsa önce kararı oku (`yol-haritasi/kararlar/`), aynı soruyu yeniden sorma.
- Karar yoksa ve adım ikinci satırdaysa en başta `yh sor --kisiye` (gerçek seçenekler: ana oturum SSH ile yürütsün /
  kişi kendisi yapsın).
- Bağımlılık döngüsüne bak: alt maddeyi kendi üst maddesine bağlı bir işle kapatmayı isteyen yol kapanamaz (K-0543,
  EKO-KTL-2b). Laptopun koşu kapsamı maddenin alanını almıyor olabilir. Amacı başka kanıt karşılıyorsa onu yaz.

## 2. Yer bul

| Konu | Kod | Test (`tests/`) |
|---|---|---|
| Kabul kapısı, `yh eko kapi <makine>` | `motor/yolharitasi/eko/kapi.py`, `motor/yolharitasi/cli.py` | `test_eko_kapi.py` |
| Devir kartı şablonu | `motor/yolharitasi/eko/katilim.py` | `test_eko_katilim.py` |
| Katılım denetimi (`--katilim`) | `kur_kullanici.py`, `motor/yolharitasi/ortam.py` | `test_kur_kullanici.py` |
| Uzak komut | `motor/yolharitasi/uzak_ssh.py` | `grep -l uzak_ssh tests/*.py` |

Kurulu kart: `yol-haritasi/rapor/laptop-katilim-karti.md`. Hesap ve SSH: `docs/TASARIM.md` §32 (yalnız o bölüm).

## 3. Kapı ve iki makine kodu

- Makine `git` çağrısı olarak soyutlanır (`yerel_git`, `ssh_git`). Yeni denetim aynı biçimde yazılır ki testte iki
  yerel klonla koşsun.
- Sınama yalnız `refs/yh/kapi/` altına iter ve ref'i siler; dal, çalışma ağacı, HEAD ve `origin/main` değişmez.
- Uzak kabuk cmd ya da PowerShell olabilir: uzak argüman `_GUVENLI` kalıbından geçer, kalıbı gevşetme; kaçış
  gerektirmeyen yol bul.
- `ssh` her zaman `ssh_komutu()` ile: Windows'ta PATH'teki Git ssh'i anahtar ajanını görmez.
- `origin` ortak Gitea deposu, ek push adresi (GitHub yansısı) olabilir. Sınama ref'i tek depoya gitmeli
  (`_tek_uzak`); yoksa sahiplik yarışı iki depoda ayrışır.
- Canlı depoyu klonlayan test klondan sonra `git switch -C main` yapar: tam takım ayrık HEAD'de koşar.

## 4. Kart ve elle adımlar

- Karta parola, token, özel anahtar yazılmaz. Bilinmeyen değer `<…>` kalır; gerçek kartta `<…>` bırakma.
- Karttaki ön koşulu (depo açık mı, uzak adresi ne) koşmadan "hazır" sayma.
- Var olan klon taşınmaz (K-0342). Laptoptaki commit'siz dosya silinmez, ayrı dala alınır.
- `origin` değişimi iki makinede birlikte yapılır; tek yanlı değişim ana dalları ayrıştırır.

## 5. Kanıt ve kapanış

- Sahte ssh ve yerel klon testi gerçek makine kanıtı değildir: "gerçek iki makinede koşulmadı" diye yaz.
- Gerçek koşunun kanıtı: komut çıktısı, SHA, birleşim sayısı, `yol-haritasi/rapor/eko-kapi-<makine>.md`. KALDI satırı
  varsa madde kapanmaz.
- Test paket olarak koşulur (`py -3.12 -m unittest tests.test_eko_kapi`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`.
- `yh bitti <KOD> --kanit "test N/N tests/… · dosya: <yol> · ruff/mypy temiz"`; elle adımda `ölçüm: <komut> <sayı>`.
