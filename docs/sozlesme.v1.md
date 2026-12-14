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

## `yh gorevler --json`

Girdi: yok. Bütün kayıtlı projelerin (bulunulan proje, şirket deposunda `projeler/` altındaki kardeşleri, `[[motor]]`
kayıtları) açık işleri dört grupta. Salt okur. Bir proje okunamazsa `hatalar`a düşer, öbürleri raporlanır.

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `uretildi` | metin | ISO 8601 |
| `projeler` | liste | okunan projelerin adları (metin) |
| `hatalar` | liste | okunamayan projeler (metin) |
| `calisiyor` | liste | `[/]` ya da canlı işçideki maddeler; en yeni değişiklik önde |
| `calisiyor[].proje` | metin | proje adı |
| `calisiyor[].kod` | metin | madde kodu |
| `calisiyor[].baslik` | metin |  |
| `calisiyor[].durum` | metin | grubun adı |
| `calisiyor[].bekledigi` | metin | neyi beklediği, tek cümle |
| `calisiyor[].son_degisiklik` | metin | maddenin son olayının zamanı (ISO 8601; yoksa boş) |
| `seni_bekliyor` | liste | `[?]`, kutuda sorusu olan, `kisi::` taşıyan ya da onay bekleyen maddeler; en yeni değişiklik önde |
| `seni_bekliyor[].proje` | metin | proje adı |
| `seni_bekliyor[].kod` | metin | madde kodu |
| `seni_bekliyor[].baslik` | metin |  |
| `seni_bekliyor[].durum` | metin | grubun adı |
| `seni_bekliyor[].bekledigi` | metin | neyi beklediği, tek cümle |
| `seni_bekliyor[].son_degisiklik` | metin | maddenin son olayının zamanı (ISO 8601; yoksa boş) |
| `durdu` | liste | `[!]` ya da açık sorunu olan maddeler; en yeni değişiklik önde |
| `durdu[].proje` | metin | proje adı |
| `durdu[].kod` | metin | madde kodu |
| `durdu[].baslik` | metin |  |
| `durdu[].durum` | metin | grubun adı |
| `durdu[].bekledigi` | metin | neyi beklediği, tek cümle |
| `durdu[].son_degisiklik` | metin | maddenin son olayının zamanı (ISO 8601; yoksa boş) |
| `bitti_son_24s` | liste | son 24 saatte kapanan maddeler; en yeni değişiklik önde |
| `bitti_son_24s[].proje` | metin | proje adı |
| `bitti_son_24s[].kod` | metin | madde kodu |
| `bitti_son_24s[].baslik` | metin |  |
| `bitti_son_24s[].durum` | metin | grubun adı |
| `bitti_son_24s[].bekledigi` | metin | neyi beklediği, tek cümle |
| `bitti_son_24s[].son_degisiklik` | metin | maddenin son olayının zamanı (ISO 8601; yoksa boş) |

Örnek:

```json
{"sozlesme": "v1", "uretildi": "2026-12-13T15:10:00+03:00", "projeler": ["a", "b"], "hatalar": [],
 "calisiyor": [{"proje": "a", "kod": "BE-SES-2", "baslik": "Node yolunu kapat", "durum": "calisiyor",
                "bekledigi": "Yürüyor; kapanış kanıtı bekleniyor.", "son_degisiklik": "2026-12-13T15:05:00+03:00"}],
 "seni_bekliyor": [], "durdu": [], "bitti_son_24s": []}
```

## `yh ozet sabah --json`

Girdi: yok. Kişiye kısa sabah özeti (P11): kaynak `yh gorevler`, son 24 saatin olay günlüğü ve soru kutusu. Salt okur.
`metin` en çok 80 kelime, `maddeler` en çok 5; en acil önce (sorular en eski önce, sonra onay / el işleri, sonra duran işler).

| alan | tip | anlam |
|---|---|---|
| `sozlesme` | metin | `v1` |
| `uretildi` | metin | ISO 8601 |
| `bekleyen_sayi` | tamsayı | seni bekleyen şey sayısı (görevler + görevlerde görünmeyen kutu soruları) |
| `ilk_satir` | metin | "N şey seni bekliyor" ya da "Seni bekleyen bir şey yok" |
| `maddeler` | liste | en çok 5 madde, en acil önce |
| `maddeler[].sira` | tamsayı | 1'den başlar |
| `maddeler[].proje` | metin | proje adı |
| `maddeler[].kod` | metin | madde kodu ya da kutu kimliği |
| `maddeler[].tur` | metin | `soru` \| `onay` \| `durdu` |
| `maddeler[].metin` | metin | kısa açıklama |
| `son_24_saat` | metin | son 24 saatin tek cümlelik özeti |
| `metin` | metin | kişiye gidecek düz metin (ilk satır + maddeler + son 24 saat) |
| `kelime` | tamsayı | `metin`in kelime sayısı (en çok 80) |

Örnek:

```json
{"sozlesme": "v1", "uretildi": "2026-12-14T08:30:00+03:00", "bekleyen_sayi": 2, "ilk_satir": "2 şey seni bekliyor",
 "maddeler": [{"sira": 1, "proje": "a", "kod": "BE-KOS-2", "tur": "soru", "metin": "Cevabın bekleniyor: Hangi renk?"},
              {"sira": 2, "proje": "b", "kod": "BE-KOS-1", "tur": "onay", "metin": "Elle yapman bekleniyor (kisi:: el)."}],
 "son_24_saat": "Son 24 saatte 3 iş bitti.",
 "metin": "2 şey seni bekliyor\n1. a BE-KOS-2: Cevabın bekleniyor: Hangi renk?\n2. b BE-KOS-1: Elle yapman bekleniyor (kisi:: el).\nSon 24 saatte 3 iş bitti.",
 "kelime": 24}
```
