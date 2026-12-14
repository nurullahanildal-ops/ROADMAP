# Bitmiş iş kapısı eksik denetliyor

`kapi.py` içindeki `eksikler(degisen, kanit, boy, alanlar)` bir madde kapanmadan önce eksikleri listeler. Bugün
yalnız ilk kuralı (yanlış) uyguluyor. Kurallar ve iletiler (sıra bu, ileti metni aynen):

1. `motor/` altında bir `.py` dosyası değiştiyse `tests/` altında da bir dosya değişmiş olmalı → `"test değişmedi"`.
2. Kod (kural 1'deki anlamda) değiştiyse kanıtta test izi olmalı: `Ran N test(s)` ile `OK`, ya da paralel koşucu
   özeti `N OK` (ör. `4417 OK`) → `"kanıtta test izi yok"`.
3. Kod değiştiyse `CHANGELOG.md` (kökte) değişmiş olmalı → `"CHANGELOG değişmedi"`.
4. `boy` `L` ya da `XL` ise `alanlar["arastirma"]` boş olmayan metin olmalı → `"araştırma yok"`.

`degisen` yolları Windows (`\`) ya da `/` biçiminde ve `./` ile başlayabilir. `motor/README.md` gibi `.py`
olmayan dosya kod sayılmaz. Eksik yoksa boş liste.
