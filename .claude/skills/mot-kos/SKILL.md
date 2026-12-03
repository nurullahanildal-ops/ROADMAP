---
name: mot-kos
description: >
  yol-haritasi deposunda «mot-kos» iş türü (MOT-KOS-NN kodlu maddeler) için çalışma rehberi: yh kos koşu motoru
  (motor/yolharitasi/kos.py), sürücü, paralel yuva / iş ağacı, kilit, taban, deneme kaydı, işçi paketi ve kapanış.
  Paket `MOT-KOS-` ile başlıyorsa, kos.py / esdongu.py / olcum.py / hat.py ya da tests/test_*kos*, test_esdongu*,
  test_paralel* dosyalarına dokunuluyorsa ya da koşu, kilit, yuva, kanıt reddi, "deneme kapanmadı" konusu varsa kullan.
---

# mot-kos: koşu motoru işleri

Amaç: kos işini ilk denemede, reddedilmeden kapatmak. Sözleşmenin tamamı `skills/yh/reference/kos.md`; burada yalnız
bu iş türünde tekrar eden tuzaklar var. Tasarım kaynağı `docs/TASARIM.md` (yalnız gereken §).

## Başlarken

1. `yh goster <KOD>`; pakette `ara kayıt` / `önceki iz` varsa önce onu doğrula, yapılmışı yeniden yazma.
2. Dokunacağın dosyalarda başka oturumun commit'siz değişikliği olabilir (`git status`, `git diff --stat <yol>`).
   Onu silme, geri alma, stash'leme (K-0141). Senin işinle karışıyorsa `yh sor --kisiye` ile dur.
3. Kökte `.yh-yuva` varsa kendi iş ağacındasın: yalnız orada yaz; `yh bitti`, `yh ara` yine ana köke yazar.
4. Büyük dosyalar (`kos.py` ~2800 satır): bütün okuma; `grep -n` ile işlevi bul, en çok 60 satır `sed -n`.

## Kod yazarken

- Kaynak değişikliği Edit aracıyla. Bash heredoc ters bölüyü yutar; gerekirse `<<'EOF'` ve ileri eğik yol.
- Yeni dosya yazmadan önce `git ls-files <yol>`: var olanı ezme.
- Write aracı CRLF yazabilir; yeni dosyada `grep -c $'\r' <yol>` 0 olmalı (depo LF).
- Windows tuzakları:
  - pid canlılığı `os.kill` ile sorulmaz; `olay.pid_canli` kullan.
  - Kilit dosyası açıkken `unlink` PermissionError verir; bırakmada yeniden dene, bayat kilidi pid ile ayır.
  - Arka plan süreci yalnız `CREATE_NO_WINDOW` (+ `CREATE_NEW_PROCESS_GROUP`); `DETACHED_PROCESS` pencere açar.
  - Git'e yol listesi stdin'den `-z` (NUL ayraçlı) verilir.
  - Alt süreç testinde çocuğun env'ine `PYTHONIOENCODING=utf-8`.
- Dış etkili yol (tarayıcı, bildirim, ağ, limit tazeleme) test ortamında baştan kapalı olmalı (`YH_TARAYICI=0`).
- Yalnız standart kitaplık, Python 3.11+ ile uyumlu (3.12'ye özgü API kullanma).

## Test

- Madde testi `tests/test_<konu>_<NN>.py` (ör. `test_paralel_kapanis_81.py`). Miras alınan test sınıfına test ekleme:
  ayrı alt sınıf aç.
- Eşzamanlılık / paralel testleri yük altında kararsız olabilir: süre sınırını cömert tut, sahte işçi kullan.
- Sıra: maddenin testi, sonra paketteki `test` satırı (etkilenen test modülleri), `uvx ruff check .`,
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz: sürücü birkaç işte bir ayrı kopyada koşar.
- Yazdığın / değiştirdiğin test dosyasını ve dokunduğun başka modülün testini (`grep -l <modül> tests/`) listeye ekle.
- Etkilenen testlerde senin dokunmadığın test düşüyorsa: `yh kos onceki-test`; önceden varsa kanıta yalnız kendi testini yaz.

## Kapanış (kanıt reddi en sık sebep)

`yh bitti <KOD> --kanit "…"`. Tanınan biçimler: `test N/N`, `ölçüm … sayı`, `dosya: yol`, commit SHA, `kişi: K-NNNN`.

- `test N/N`: gerçek çıktıdaki sayı; N ve M eşit değilse yazma (önceki hata ayrı anılır).
- `dosya:` yolu depo-göreli ve boşluksuz; boşluklu not için üst klasörü ver, adı düz metinle ekle.
- Commit SHA yalnız bu depoda var olan; commit'lenmemiş iş için SHA yazma. Commit işçinin değil, sürücünün işi.
- Örnek: `--kanit "test 3/3 tests/test_olay_kilit.py · dosya: motor/yolharitasi/olay.py · ruff/mypy temiz"`.

## Soru / engel

- Korunan yol (`.claude/`, kişinin not gövdesi) işçiye kapalı: yazman gerekirse kapatma, `durum: kapanmadı` + neden.
- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa: `yh ders ekle` (BEYİN'e yazılmaz).
