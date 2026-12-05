---
name: mot-hrt
description: >
  yol-haritasi deposunda «mot-hrt» iş türü (MOT-HRT-NN kodlu maddeler) için çalışma rehberi: kendi harita paneli
  (VS Code eklentisi `eklenti/yh-harita`, `harita/harita.html` + `harita/kokpit.js`, `harita.json` verisi, tarayıcı
  yedeği, .vsix paketi). Paket `MOT-HRT-` ile başlıyorsa, harita*.py / vsix.py / kokpit.js / harita.html /
  extension.js ya da tests/test_harita*.py, test_eklenti*.py dosyalarına dokunuluyorsa ya da kokpit, webview, panel
  düğmesi, kenar görünümü, canlı bant, "panel yenilenmiyor" konusu varsa kullan.
---

# mot-hrt: harita paneli işleri

Amaç: panel işini ilk denemede, VS Code'da gerçekten çalışır biçimde kapatmak. Ana hedef VS Code webview'ı; tarayıcı
sayfası yedektir (F-0012). Tasarım `docs/TASARIM.md` §11 (yalnız o bölüm, `grep -n "^## 11"`).

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def \|^function "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test (`tests/`) |
|---|---|---|
| Veri (`_durum/harita.json`: pano, sorular, sorunlar, kararlar) | `motor/yolharitasi/haritaveri.py` | `test_haritaveri*.py` |
| Çizim (saf `kokpitHtml(veri)`, kutular, bağ çizimi) | `harita/kokpit.js` | `test_harita_kokpit*.py`, `test_harita_metro*.py` |
| Sayfa iskeleti, stil, tık, durum saklama | `harita/harita.html` | `test_harita_panel.py`, `test_harita_yerlesim.py` |
| Eklenti: webview, CSP, kenar görünümü, canlı bant, komut düğmeleri | `eklenti/yh-harita/extension.js` | `test_eklenti*.py`, `test_harita_webview.py`, `test_harita_kenar.py` |
| Tarayıcı yedeği (`_durum/Harita.html`), açıcı | `motor/yolharitasi/harita_sayfa.py` | `test_harita_sayfa.py`, `test_harita_ac.py` |
| Eklenti paketi (`yh kur --vsix`; `--onay` olmadan yalnız gösterir) | `motor/yolharitasi/vsix.py` | `test_vsix.py` |

`motor/yolharitasi/harita.py` panel değil, harita modelidir (notlar, kimlik, ağ); oraya dokunmak her komutu etkiler.

## 2. Katman kuralı

- Mantık motorda (`haritaveri.py`), sayfa yalnız çizer. Yeni bilgi: önce veri alanı + testi, sonra çizim.
- `kokpitHtml` saf kalır (DOM yok): node ile sınanır, sayfa ve panel aynı betiği kullanır.
- Depo yolu varsayma: kurulu eklenti sayfa dosyalarını kendi içinde taşır, motor yolu `kaynak.json`'dan gelir.
  `harita/` altına yeni dosya eklersen `vsix.py` paketine girdiğini `test_vsix.py` ile doğrula.
- Komut düğmesi eklersen: webview'dan gelen alan komuta serbest girmez; kod / ad motorda denetlenir, yazan işlem
  kişi onay penceresinden geçer.

## 3. Webview kuralları (geçmiş hatalar)

- Renk `--vscode-*` tema değişkeninden (açık / koyu / yüksek karşıtlık), tarayıcı yedeğine geri dönüş değeriyle.
  Dar panel (400 px) bozulmaz. CSP + nonce; satır içi işleyici ve dış kaynak yok.
- Yeniden çizim tık, kaydırma ve odağı kaybettirir: `webview.html` baştan yüklenmez, `postMessage` ile gövde gider;
  aynı HTML gelirse çizilmez; iç kaydırma ve odak anahtarla saklanıp geri konur; durum `vscode.setState`.
- Tıkta `e.target` sınıfına bakma; `closest("button, a, …")`.
- Metin `esc` ile kaçışlanır (not başlığı, kişi cevabı güvenilmez girdidir).
- Git'e ya da haritaya yazan panel komutu bitince `harita.json` yenilenir (`cli.py` `_istek_panel_yenile`; kısmi
  başarıda da, `finally`). Yoksa panel eski dosyayı yollar, düğme açık kalır.
- Cevaplanan soru «Senden beklenen»den düşer; yeni soru eski seçenek / öneri satırlarını siler; kalıp seçenek yok.
- `harita.json` geçici dosya + `os.replace` ile yazılır (`haritaveri.yaz`); doğrudan yazma.
- Harita taramasını madde başına çağrılan işleve koyma (O(n²)); yüklenmiş `Harita` nesnesinde bir kez hesapla.

## 4. Test

- Testler tarayıcı açmaz: açıcı enjekte et (sahte `acici`). `webbrowser.open`'ı mock'lamak korumayı delebilir;
  `tests/__init__.py` alt katman korumasını ve `YH_TARAYICI=0` davranışını bozma. Testi paket olarak koş
  (`py -3.12 -m unittest tests.test_harita_sayfa`), yoksa koruma yüklenmez.
- JS davranışı node ile, sahte `vscode` / DOM üzerinden sınanır (`test_harita_webview.py` `calistir` örneği). node
  yoksa test atlanır: kanıta "atlandı" yaz, geçti sayma.
- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <dosya adı> tests/*.py`), sonra `uvx ruff check .`
  ve `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz.
- Senin dokunmadığın test düşüyorsa: `yh kos onceki-test`.

## 5. Kapanış

`yh bitti <KOD> --kanit "test N/N tests/… · dosya: harita/kokpit.js · ruff/mypy temiz"`.

- `test N/N` gerçek çıktıdaki sayı. Gözle bakılmadıysa "VS Code'da görülmedi" de; node testi görsel kanıt değildir.
- Eklenti kurulumu / `--onay` kişinindir; işçi kurmaz.
- Write aracı CRLF yazabilir: `grep -c $'\r' <yol>` 0 olmalı. Başka oturumun commit'siz değişikliğine dokunma (K-0141).

## 6. Soru / engel

- Korunan yol (`.claude/`, kişinin not gövdesi) işçiye kapalı.
- Kişiye soru: `yh sor --kisiye "<soru>" --dugum <KOD> --secenek "<gerçek A>" --secenek "<gerçek B>" --oneri "<A>"`.
- Ders çıktıysa `yh ders ekle` (BEYİN'e yazılmaz).
