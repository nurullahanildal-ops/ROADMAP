---
name: mot-kos
description: >
  yol-haritasi deposunda MOT-KOS-NN kodlu maddeler (koşu motoru: yh kos, sürücü, paralel yuva, kilit, kanıt reddi)
  için çalışma rehberi. Yalnız paket ya da istek `MOT-KOS-` koduyla geliyorsa kullan.
---

# mot-kos: koşu motoru işleri

Amaç: kos işini ilk denemede, reddedilmeden kapatmak. Sözleşmenin tamamı `skills/yh/reference/kos.md`; burada yalnız
bu iş türünde tekrar eden tuzaklar var. Paket sözleşmesinde yazan kurallar burada yinelenmez. Tasarım kaynağı `docs/TASARIM.md` (yalnız gereken §).

## Başlarken

1. Pakette `ara kayıt` / `önceki iz` varsa önce onu doğrula, yapılmışı yeniden yazma.
2. Dokunacağın dosyalarda başka oturumun commit'siz değişikliği olabilir (`git status`, `git diff --stat <yol>`).
   Senin işinle karışıyorsa `yh sor --kisiye` ile dur.
3. Okumayı dar tut (token burada gider): `kos.py` ~4700 satır, bütün okuma; `grep -n` ile işlevi bul, en çok 60 satır
   `sed -n`. Test dosyasında da aynı. Test çıktısı `-q 2>&1 | tail -20`; aynı bölümü iki kez okuma.

## Kod yazarken

- Kaynak değişikliği Edit aracıyla. Bash heredoc ters bölüyü yutar; gerekirse `<<'EOF'` ve ileri eğik yol.
- Write aracı CRLF yazabilir; yeni dosyada `grep -c $'\r' <yol>` 0 olmalı (depo LF).
- Windows tuzakları:
  - pid canlılığı `os.kill` ile sorulmaz; `olay.pid_canli` kullan.
  - Kilit dosyası açıkken `unlink` PermissionError verir; bırakmada yeniden dene, bayat kilidi pid ile ayır.
  - Arka plan süreci yalnız `CREATE_NO_WINDOW` (+ `CREATE_NEW_PROCESS_GROUP`); `DETACHED_PROCESS` pencere açar.
  - Git'e yol listesi stdin'den `-z` (NUL ayraçlı) verilir.
  - Alt süreç testinde çocuğun env'ine `PYTHONIOENCODING=utf-8`.
- Dış etkili yol (tarayıcı, bildirim, ağ, limit tazeleme) test ortamında baştan kapalı olmalı (`YH_TARAYICI=0`).

## Test

- Koşulacak olan paketteki `test` satırı. Tam takımı işçi koşmaz, sürücü koşar.
- Madde testi `tests/test_<konu>_<NN>.py` (ör. `test_paralel_kapanis_81.py`). Miras alınan test sınıfına test ekleme:
  ayrı alt sınıf aç.
- Eşzamanlılık / paralel testleri yük altında kararsız olabilir: süre sınırını cömert tut, sahte işçi kullan.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.

## Kapanış (kanıt reddi en sık sebep)

`yh bitti <KOD> --kanit "…"`. Tanınan biçimler: `test N/N`, `ölçüm … sayı`, `dosya: yol`, commit SHA, `kişi: K-NNNN`.

- `test N/N`: gerçek çıktıdaki sayı; N ve M eşit değilse yazma (önceki hata ayrı anılır).
- `dosya:` yolu depo-göreli ve boşluksuz; boşluklu not için üst klasörü ver, adı düz metinle ekle.
- Commit SHA yalnız bu depoda var olan; commit'lenmemiş iş için SHA yazma.
- Örnek: `--kanit "test 3/3 tests/test_olay_kilit.py · dosya: motor/yolharitasi/olay.py · ruff/mypy temiz"`.
