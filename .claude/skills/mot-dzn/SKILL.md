---
name: mot-dzn
description: >
  yol-haritasi deposunda «mot-dzn» iş türü (MOT-DZN-NN kodlu maddeler, "Düzen: her madde yerli yerinde") için çalışma
  rehberi: `yh tasi` (alan ve proje arası taşıma, yeni kimlik, yönlendirme satırı), sorgunun L / M / N düzen geçişleri
  ve `tasi` / `sirala` / `havuz` cevapları. Paket `MOT-DZN-` ile başlıyorsa, tasi.py, tests/test_tasi*.py ya da
  tests/test_sorgu_duzen.py dosyalarına dokunuluyorsa ya da yanlış alandaki, ters sıradaki, gereksiz maddeyi taşıma /
  sıralama / havuza alma konusu varsa kullan.
---

# mot-dzn: harita düzeni işleri

Amaç: haritayı bozmadan taşımak, sıralamak ve elemek. Kaynak fikir F-0063 (`yh goster` ile; bütün not okunmaz).
Sorgu motorunun genel işleyişi `mot-srg` skill'inde; burada yalnız düzen kısmı var.

## 1. Yer bul

Büyük dosya bütün okunmaz: `grep -n "^def "` ile işlevi bul, en çok 60 satır `sed -n`.

| Konu | Kod | Test |
|---|---|---|
| Taşıma: `tasi`, `_tasi`, `_sinir_denetle`, `_baglari_yaz`, geri alma | `motor/yolharitasi/tasi.py` | `tests/test_tasi.py` |
| Projeler arası hedef (`--hedef <proje>:ALAN`, `hedef_motor`) | `motor/yolharitasi/proje.py`, `tasi.py` | `tests/test_tasi_proje.py` |
| Geçişler L yanlış yer (`gecis_l`), M sıra (`gecis_m`), N gereklilik (`gecis_n`), eşikler `L_*`, `N_GUN` | `motor/yolharitasi/sorgu_tara.py` | `tests/test_sorgu_duzen.py` |
| Cevap uygulama: `duzen_uygula`, `_tasi_uygula`, `_sirala_uygula` | `motor/yolharitasi/sorgu_uygula.py` | `tests/test_sorgu_duzen.py` |
| Komut girişi (`yh tasi <ID> --hedef [proje:]ALAN [--sim]`) | `motor/yolharitasi/cli.py` | `tests/test_cli_esleme.py` |

## 2. Taşımanın değişmezleri

Bunlardan birini bozan değişiklik haritada veri kaybı ya da kırık bağ demektir; her biri için test kalsın.

- Kaynakta yönlendirme satırı kalır: `[-]` + `tasindi:: <proje>:<yeni kod>` (K-0289). Eski kimlik çözülür, numarası
  yeniden kullanılmaz. `:` içermeyen `tasindi::` eski alan işaretidir (`yh yeniden`), yönlendirme sayılmaz.
- Önce hedef yazılır, sonra kaynak: yarıda kalırsa kayıp olmaz. `yh dogrula` taşıma öncesinden çok hata verirse
  bütün notlar eski haline döner. İki projede iki kilit sabit sırayla alınır.
- `--sim` hiçbir dosyaya yazmaz.
- `[/]` madde ve `[id:: …]` olmayan madde taşınmaz.
- Başka projeye yalnız `[[motor]]` listesindeki yh kurulu projeye yazılır (K-0283); çözülemeyen, belirsiz ya da kurulu
  olmayan hedefte hiçbir yere yazılmaz.
- Proje sınırını aşan bağı olan dal reddedilir (`_sinir_denetle`). Bunu gevşetmek MOT-DZN-2b işidir; önce o maddenin
  durumuna ve cevabına bak (`yh goster MOT-DZN-2b`).
- Hedef not doluysa dal devam notuna kök olarak gider (MOT-BAS-7).

## 3. Geçiş ve cevap kuralları

- L / M / N `sorgu_tara.tara` içinde `DUZEN_FONKSIYONLARI` ile koşar; bulgu `_b(...)` + `_madde_kanit` ile kanıt taşır,
  kanıtsız bulgu düşer. N, aynı maddenin D bulgusunu kapsar.
- Cevap eşlemesi `DUZEN`: L `tasi[:[proje:]ALAN]`, M `sirala`, N `havuz` (`onay:: havuz`). Önce iş yapılır, sonra
  `kisi` kaynaklı karar yazılır; iş yapılamazsa karar yok, bulgu açık kalır. Düzeltme maddesi açılmaz.
- `duzen_uygula` bulgu özetini düzenli ifadelerle okur (`_ADAY_ALAN`, `_ADAY_MOTOR`, `_IPTAL_BAG`, `_TERS_BAG`,
  `_ORTAK_DOSYA`). Geçişte özet cümlesini değiştirirsen ifadeyi ve testi aynı işte güncelle; yoksa cevap sessizce
  uygulanamaz olur.
- `sirala` kimlik ve bağ numarası değiştirmez: iptal bağı siler, eksik bağı ekler ya da beklenen bloğu öne alır.
- L eşiği değişirse gerçek haritada bulgu sayısını ölç (yalnız `tara`, uygulama yok) ve kanıta yaz: gürültü artışı
  birim testte görünmez.

## 4. Test

- Testte gerçek harita taşınmaz: `tests/ornek.py` `KasaTesti` geçici kasa kurar; ikinci proje `ornek.kur(...)` +
  `[[motor]]` satırı (örnek `test_tasi_proje.py`). Elle deneme gerekirse haritanın kopyasında.
- Geçici proje gerçek `~/.yolharitasi/yerimleri.jsonl` dosyasına yazmasın: gizlilik bulgusu üretir.
- Red testinde "hiçbir dosya değişmedi"yi bayt karşılaştırmasıyla doğrula (`_dosyalar`).
- Paketteki `test` satırı + dokunduğun modülün testleri (`grep -l <modül> tests/`), sonra `uvx ruff check .` ve
  `uvx --python 3.12 mypy motor`. Tam takımı işçi koşmaz. Senin dokunmadığın test düşüyorsa `yh kos onceki-test`.

## 5. Kapanış

- Dosya listesi yetmiyorsa (yeni bayrak `cli.py`, biçim `bicim.py` / `dogrula.py` ister) sessizce taşma: `yh sor`
  ile sor ya da kalan kısım için `yh ekle` öner.
- `yh bitti <KOD> --kanit "test N/N … · ruff/mypy temiz"`: N gerçek çıktıdaki sayı. `dosya:` yolu boşluksuz olmalı;
  harita notu adları boşluklu, onları `dosya:` ile verme.
- Belge işi (MOT-DZN-5b): `skills/yh/reference/sorgula.md` ve TASARIM §27 geçiş listesi koda göre yazılır.
- Kaynak değişikliği Edit ile; Write CRLF yazabilir (`grep -c $'\r' <yol>` 0). Ağaç paylaşılır: stash / restore yok.
