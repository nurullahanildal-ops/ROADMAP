---
name: mot-ekp
description: >
  yol-haritasi deposunda «mot-ekp» iş türü (MOT-EKP-NN kodlu maddeler, ekip kipi: iki makine aynı haritada) için
  çalışma rehberi: ref sahipliği, üye / ana akışı, `yh ekip` komutları, nabız ve uzaktan başlatma, kendiliğinden
  eşitleme, birleşme. Paket `MOT-EKP-` ile başlıyorsa, ekip*.py, sahiplik.py ya da tests/test_ekip_*.py dosyalarına
  dokunuluyorsa ya da laptop / masaüstü koşusunun takılması, aynı işi iki makinenin alması, dal birleşmeme, numara
  çakışması, panellerin ayrışması konusu varsa madde kodu başka olsa da kullan.
---

# mot-ekp: ekip kipi işleri

Amaç: iki makine birbirini beklemeden aynı haritada iş alsın, hiçbir iş ve kişi metni kaybolmasın.
Davranışın tarifi `docs/TASARIM.md` §31 (yalnız o bölüm okunur). Kaynak fikir F-0067.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def "`, sonra en çok 60 satır `sed -n`. Kod `motor/yolharitasi/` altında.

| Konu | Kod | Test |
|---|---|---|
| Sahiplik ref'i: `al`, `devral`, `birak`, `liste`, `bayat`, `makine_adi` | `ekip.py` | `tests/test_ekip_sahip.py` |
| Seçim ve çakışma kuralı: `cakisma`, `engel`, `zincir`, `sec` | `sahiplik.py` | `tests/test_sahiplik.py` |
| Koşu akışı: `on_kosul`, `sahiplen`, `dal_ac`, `kapat`, `ana_it`, `uye_esitle` | `ekip_kos.py` | `tests/test_ekip_kos.py` |
| Dal alma: `dallar`, `sina`, `birlestir`, `oto_al` | `ekip_kos.py` | `tests/test_ekip_al.py` |
| Bırakılmış iş (nabızla) | `ekip_terk.py` | `tests/test_ekip_terk.py` |
| İstek, nabız, `dinle`, Windows görevi | `ekip_uzak.py` | `tests/test_ekip_uzak.py` |
| Kendiliğinden eşitleme (`[ekip] oto_esitle`) | `ekip_esit.py` | `tests/test_ekip_esit.py` |
| Ortak panel görünümü | `ekip_gorunum.py` | `tests/test_ekip_gorunum.py` |
| K- / S- numarası makineler arası | `bilgi.py`, `islem.py` | `tests/test_ekip_numara.py` |
| Gece koşusunun öbür makineyi beklemesi: `ekip_bekler_mi`, `ekip_bekle` | `kos.py` | `tests/test_kos_ekip_bekle.py` |

## 2. Değişmezler

- Ekip ayarı (`git config yh.ekip`) yoksa koşu bit bit eskisi gibi davranır. Her yeni yol bu koşulun arkasında.
- Uzak ref yalnız yoksa oluşturulur (`--force-with-lease=<ref>:`): atomiklik buradan gelir. Ana dal zorlamasız itilir.
- Kişiye `--zorla` sorulmaz; bırakılmış iş nabız ve süreyle çözülür. İtilmiş ama birleşmemiş dalı olan iş açılmaz.
- Otomatik adım harita notu (`yol-haritasi/**.md`) dışında kirli ağaca ve birleşme ortasına dokunmaz. Uzun süren iş bu
  denetimi her commit / birleşim öncesi yeniden yapar, başta bir kez değil.
- İstek ref'i yalnız kip taşır, komut taşımaz: uzaktan komut çalıştırma yolu açılmaz.
- `_durum/`, `.yolharitasi/`, `.yh-is/` makineye özeldir, git izlemez.
- Harita notu birleşmesi `.gitattributes` sürücülerindedir (`yh-uretilen`, `yh-not`): kişi metni üç yollu kalır.

## 3. Bilinen tuzaklar

Ayrıntı `yol-haritasi/hafiza/` altında; ilgili belirti varsa `grep -il <sözcük>` ile bul.

- Hata iletisi: git çakışan dosyaları stdout'a basar; yalnız stderr yazan hata boş görünür.
- `commit: yh ekip: ` önekli commit işçinin meşru kapanışıdır; koruma bunu ihlal saymamalı.
- Konsolsuz `pythonw` görevinde her git çağrısı pencere açar; çözüm `motor/yolharitasi/konsol.py`, atlayan `Popen` yazma.
- `ekip al sina` geçici ağacı dalsız açtığı için yanıltıcı KIRIK verebilir: düşen testi geçici dallı iş ağacında doğrula.
- `yh ekle` madde kodunu yalnız yerel notlardan sayabilir: ekledikten sonra `origin/yh/*` dallarında aynı kodu ara.
- Panel yalnız yerel ağacı sayarsa makineler ayrışır: sayı yerel ∪ ana ∪ birleşmemiş dallar ∪ nabız.

## 4. Test

- Testte gerçek uzak depoya, GitHub'a ve Windows görevine dokunulmaz. `tests/test_ekip_kos.py` içindeki
  `EkipKurulum` iki klonlu yerel düzeneği kurar; yeni test ondan türer.
- Yarış ve eşitleme işinde iki klondan da bak: biri yazar, öteki `fetch` sonrası ne görüyor.
- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz.

## 5. Sınır ve kapanış

- Gerçek ağ denemesi (fetch / push), `yh ekip dinle --kur`, başka makinede koşu başlatma işçinin işi değil: kişiye
  `yh sor` ile gider. Gerçek makine denemesi gerektiren madde yerel testle `[x]` yapılmaz.
- Davranış değiştiyse TASARIM §31 ve README "İkinci makine: ekip kipi" aynı işte güncellenir (maddenin dosyalarındaysa).
- `yh bitti <KOD> --kanit "test N/N … · ruff/mypy temiz"`: N gerçek çıktıdaki sayı. `dosya:` yolu boşluksuz olmalı.
- Kaynak değişikliği Edit ile; Write CRLF yazabilir (`grep -c $'\r' <yol>` 0). Ağaç paylaşılır: stash / restore yok.
