# Dış sözleşme v1

Dış ajanların (ör. Varez, Jarvis, sesli asistan) okuduğu dört JSON ucu. Her başarılı çıktı ve JSON hata çıktısı
`"sozlesme": "v1"` alanını taşır. Kod tarafı: `motor/yolharitasi/sozlesme.py`; denetim: `tests/test_sozlesme_v1.py` her ucu
örnek haritada çalıştırır, aşağıdaki tablolardaki her alanın varlığını ve tipini denetler; tablo ile testin şeması da
birbirinin aynısı olmalıdır.

## Kurallar

- Çıktı UTF-8, stdout'ta tek satır JSON. Proje klasörü dışından: `yh --kok <proje kökü> …`.
- v1 içinde yeni alan eklenebilir: okuyan taraf tanımadığı alanı yok sayar.
- Alan silinir, yeniden adlandırılır, tipi ya da anlamı değişirse sürüm `v2` olur (v1 okuyucusu kırılmasın diye).
- Tip adları: `metin` (string), `sayı` (tamsayı ya da ondalık), `tamsayı`, `mantıksal` (true / false), `liste`, `nesne`;
  `| null` alanın boş olabileceğini söyler. `a.b`: iç nesnenin alanı; `a[].b`: listedeki her öğenin alanı.
- Liste boş olabilir; öğe alanları liste doluyken geçerlidir.

## Hata biçimi

| uç | hata çıktısı | çıkış kodu |
|---|---|---|
| `yh sor durum --json`, `yh sor projeler --json` | stdout'ta JSON: `{"sozlesme": "v1", "sema": 1, "var": false, "neden": "<ileti>"}` | 2 |
| `yh kutu --json`, `yh fikir baslat --json` | stdout boş; stderr'de tek satır `yh: <ileti>` | 2 |
| hepsi | beklenmeyen hata: yığın izi | 1 ya da başka |

Koşu sürücüsü canlıyken `yh fikir baslat` çalışmaz, sıraya girer: stdout JSON değil, `kuyruğa alındı, sürücü bitince
uygulanır (yh kos durum)` satırıdır, çıkış 0 (ayrıntı: `skills/yh/reference/surucu.md`).

## `yh sor durum --json`

Girdi: yok (proje kökü `--kok` ya da bulunulan yer). Salt okur; hiçbir şey yazmaz.

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `sema` | tamsayı | eski iç biçim numarası (1); sözleşme sürümü `sozlesme`'dir |
| `var` | mantıksal | `true` (hata çıktısında `false`) |
| `uretildi` | metin | ISO 8601, saat dilimli |
| `proje` | metin | proje adı |
| `yuzde` | tamsayı | biten yaprakların yüzdesi (0-100) |
| `sayilar` | nesne | sayaçlar |
| `sayilar.toplam` | tamsayı | yaprak madde sayısı |
| `sayilar.biten` | tamsayı | biten ya da iptal |
| `sayilar.soru` | tamsayı | soru bekleyen |
| `sayilar.engelli` | tamsayı | engelli |
| `sayilar.acik_sorun` | tamsayı | açık sorun kaydı |
| `yapilan` | liste | yürüyen (`[/]`) yapraklar |
| `yapilan[].id` | metin | madde kimliği (küçük harf) |
| `yapilan[].kod` | metin | madde kodu |
| `yapilan[].baslik` | metin | başlık |
| `yapilan[].yol` | metin | alan › … › madde yolu |
| `siradaki` | nesne \| null | sıradaki hazır madde (yoksa null) |
| `siradaki.id` | metin | |
| `siradaki.kod` | metin | |
| `siradaki.baslik` | metin | |
| `siradaki.yol` | metin | |
| `sorular` | liste | soru bekleyen (`[?]`) maddeler |
| `sorular[].id` | metin | |
| `sorular[].kod` | metin | |
| `sorular[].baslik` | metin | |
| `sorular[].yol` | metin | |
| `sorular[].soru` | metin | sorunun metni (yoksa boş) |
| `sorunlar` | liste | açık sorun kayıtları |
| `sorunlar[].id` | metin | `S-…` |
| `sorunlar[].tur` | metin | sorun türü (ör. `engel`) |
| `sorunlar[].baslik` | metin | |
| `sorunlar[].madde` | metin | ilgili madde kimliği |

Örnek:

```json
{"sozlesme": "v1", "sema": 1, "var": true, "uretildi": "2026-12-13T14:54:51+03:00", "proje": "Örnek", "yuzde": 22,
 "sayilar": {"toplam": 9, "biten": 2, "soru": 1, "engelli": 0, "acik_sorun": 0}, "yapilan": [],
 "siradaki": {"id": "be-ses-2", "kod": "BE-SES-2", "baslik": "Node yolunu kapat", "yol": "Backend / Çekirdek › Ses yolu › 2"},
 "sorular": [{"id": "ui-ajn-2a", "kod": "UI-AJN-2a", "baslik": "Ayrıntıda \"işi durdur\" düğmesi",
              "yol": "UI / UX › Ajanlar ekranı › 2 › 2a", "soru": "düğme her ajanda mı, yalnız çalışan işte mi?"}],
 "sorunlar": []}
```

## `yh sor projeler --json`

Girdi: yok. Ekosistem proje kataloğunu (`<harita>/eko/*.toml` içindeki `[[proje]]`) salt okur.

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `sema` | tamsayı | eski iç biçim numarası (1) |
| `var` | mantıksal | `true` |
| `uretildi` | metin | ISO 8601 |
| `projeler` | liste | proje kayıtları |
| `projeler[].ad` | metin | kayıt adı |
| `projeler[].tur` | metin | tür (boş olabilir) |
| `projeler[].aciklama` | metin | |
| `projeler[].etiketler` | liste | metin listesi |
| `projeler[].durum` | metin | |
| `projeler[].gorunen` | metin | görünen ad (boş olabilir) |
| `hatalar` | liste | okunamayan dosya / kayıt iletileri (metin) |

Örnek:

```json
{"sozlesme": "v1", "sema": 1, "var": true, "uretildi": "2026-12-13T14:54:51+03:00",
 "projeler": [{"ad": "demo", "tur": "yazilim", "aciklama": "deneme", "etiketler": ["ornek"], "durum": "aktif", "gorunen": ""}],
 "hatalar": []}
```

## `yh kutu --json`

Girdi: yok. Bütün projelerin bekleyen soruları (ortak kutu `~/.yolharitasi/kutu.jsonl`). v1 ile çıktı nesne oldu: soru
listesi `sorular` alanındadır (önceden çıktının kendisi düz listeydi).

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `sorular` | liste | bekleyen sorular, dosya sırasıyla |
| `sorular[].kimlik` | metin | `Q-…` |
| `sorular[].proje` | metin | proje adı |
| `sorular[].kok` | metin | proje kökü (tam yol) |
| `sorular[].ajan` | metin | soran (boş olabilir) |
| `sorular[].madde` | metin | madde kimliği; fikir sürücüsü sorusunda `FS-…`; boş olabilir |
| `sorular[].soru` | metin | |
| `sorular[].oneri` | metin | şıklardan biri |
| `sorular[].secenekler` | liste | tam iki şık (metin) |
| `sorular[].serbest` | mantıksal | serbest metin cevap alır mı |
| `sorular[].zaman` | metin | ISO 8601 (saniye) |
| `sorular[].durum` | metin | `bekliyor` |
| `sorular[].tur` | metin | `bitmis_hal` \| `geri_alinamaz` (P23; eski kayıtta `bitmis_hal`) |

Örnek:

```json
{"sozlesme": "v1", "sorular": [{"kimlik": "Q-0001", "proje": "p", "kok": "C:\\Projeler\\p", "ajan": "ajan",
 "madde": "FS-0001", "soru": "Hangisi?", "oneri": "A", "secenekler": ["A", "B"], "serbest": true,
 "zaman": "2026-12-13T14:54:50", "durum": "bekliyor", "tur": "bitmis_hal"}]}
```

Cevap: `yh cevap <Q-kimlik> "<şık numarası | şık metni | serbest metin>"` (düz metin çıktı).

Okuyan taraf geçiş döneminde iki biçimi de kabul etmeli: v1 nesnesi ve v1 öncesinin düz listesi. Python'da hazır
okuyucu: `yolharitasi.sozlesme.kutu_sorulari(json.loads(cikti))` (listeyi döner; tanınmayan biçimde ya da başka
sürümde `ValueError`). Depoda bu çıktıyı okuyan başka kod yoktur (eklenti ve kokpit kutuyu `harita.json`'dan okur).

## `yh fikir baslat --json`

Girdi: `yh fikir baslat "<not>" --json [--ajan AD] [--soru-turu]`. Not boşsa hata (`yh: fikir notu boş: …`, çıkış 2).
Sürücü kaydı açar, `benzer` adımını koşar. Aynı alanlar (`benzer` ve `adimlar` hariç) `yh fikir surdur <kimlik> --json`
cevabında da vardır.

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `kimlik` | metin | sürücü kaydı, `FS-0001` |
| `adim` | metin | SIRADAKİ adım (`soru`, `arastir`, …) |
| `bekliyor` | metin | `""`, `adim`, `kutu`, `kos`, `durdu` |
| `sorular` | liste | kişiye iletilecek sorular (`baslat` cevabında boş) |
| `sonraki_komut` | metin | `yh fikir surdur <kimlik> --json` |
| `benzer` | liste | notla benzeşen fikir kartları, en çok 5 |
| `benzer[].fikir` | metin | kart adı |
| `benzer[].durum` | metin | kartın durumu |
| `benzer[].benzerlik` | sayı | 0-1 |
| `adimlar` | liste | adım adları, sırayla (metin) |

Örnek:

```json
{"sozlesme": "v1", "kimlik": "FS-0001", "adim": "soru", "bekliyor": "", "sorular": [],
 "sonraki_komut": "yh fikir surdur FS-0001 --json", "benzer": [],
 "adimlar": ["benzer", "soru", "arastir", "kart", "dogrula", "yerlestir", "kos"]}
```
