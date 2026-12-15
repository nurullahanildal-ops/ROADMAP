# Ajan yönlendirme — model ve efor kademeleri

Ana oturum yönetir: işi böler, ajana verir, sonucu doğrular, commit atar. Ajanlar `.claude/agents/` altındadır. Masaüstünde
aynıları kullanıcı düzeyine (`~/.claude/agents/`) elle de kondu; bunu kuran kod yok, öbür makinede yalnız proje dosyaları
geçerlidir (aynı adda proje dosyası önce gelir).

## Kademe tablosu

| kademe | ajan | model | efor | iş | yazar mı |
|---|---|---|---|---|---|
| 0 | `Explore` | haiku | low | geniş arama, dosya ve sembol bulma | hayır |
| 1 | `yh-kosucu` | haiku | low | tam takım, ruff, mypy, yük koşusu, günlük özeti | hayır (yalnız komut) |
| 2 | `yh-paketci` | sonnet | medium | sıradan kod: S/M boy paket, test, CHANGELOG | evet |
| 3 | `yh-zor` | opus | high | zor hata, kök neden, mimari, L boy paket | evet |
| — | `yh-inceleyici` | opus | high | commit öncesi diff ↔ kabul incelemesi | hayır |

Değişmeyenler: `yh-isci` (`/yh-kos` işçisi, tek `PAKET`) ve `yh-denetci` (sorgu denetçisi) kendi kurallarıyla kalır.

## Kurallar

- **Ana oturum yönetir.** Ajan commit atmaz, push yapmaz, dal değiştirmez; kişiye soru sormaz, ana oturuma döner.
- **Kademe seçimi:** iş en alttaki uygun kademeden başlar. Boyut L ise doğrudan `yh-zor`.
- **Bir kez düşerse +1 kademe:** kabul maddesi karşılanmadıysa ya da test bir kez düştüyse iş bir üst kademeye geçer
  (`yh-paketci` → `yh-zor`). Aynı kademede aynı yol ikinci kez denenmez. `yh-zor` da düşerse iş ana oturuma döner;
  ana oturum ne denendiğini yazar, işi yarım diye bırakır ya da kişiye sonuç sorusu götürür.
- **İnceleyici her commit öncesi** (ana oturumun elle commit'leri; `/yh-kos` sürücüsünün kendi commit'i kendi kapısıyla
  kalır): ana oturum diff'i bir dosyaya yazar, kabul maddeleriyle `yh-inceleyici`'ye verir;
  `DÜZELT` gelirse düzeltir, yeniden inceletir.
- **Uzun koşu arka planda:** tam takım, yük koşusu gibi uzun işler arka planda koşar; bitince bildirim gelir, beklerken
  yoklama yapılmaz.
- **Raporlar kısa:** ajan dönüşü 8–15 satır; sayı, dosya:satır, ilk hata satırı. Uzun çıktı günlükte kalır.
- **Kanıt uydurulmaz:** koşmayan komut "koşmadı" diye yazılır.
- **Aynı oturumda yazılan ajan tipi o oturumda yüklenmez.** O zaman `Agent` aracında genel ajan ve `model` / efor
  parametresiyle aynı kademe kullanılır.

## Bağlam penceresi

`.claude/settings.json` → `modelSettings` → `claude-opus-5-5` → `autoCompactWindow: 400000`: uzun oturum 400 bin
belirteçte özetlenir. İzin listesi aynen kalır.
