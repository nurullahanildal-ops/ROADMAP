# Dış ajan sözleşmesi: başsız fikir sürücüsü

Başka bir ajanın (ör. sesli asistan) yh fikir hattını sürmesi için gereken her şey bu sayfada. Tasarım: F-0058.
Soruların kişinin telefonuna gidişi ayrı sayfada: [kanal.md](kanal.md).

## Komutlar

| komut | ne yapar |
|---|---|
| `yh fikir baslat "<not>" --json [--ajan AD] [--soru-turu]` | sürücü kaydı açar, `benzer` adımını koşar |
| `yh fikir surdur <kimlik> --json` | kaldığı adımdan sürer; çağrı başına en çok bir adım |
| `yh kutu --json` | bütün projelerin bekleyen soruları: `{"sozlesme": "v1", "sorular": [...]}` |
| `yh cevap <Q-kimlik> "<cevap>" [--kanal AD]` | kutu sorusunu kapatır; çıktı düz metin |
| `yh kos durum` | yürüyen koşunun durumu; çıktı düz metin |

Proje klasörü dışından: `yh --kok <proje kökü> …`. Çıktı UTF-8. `--json` komutları stdout'a tek satır JSON yazar.
Her JSON çıktı `"sozlesme": "v1"` taşır; uçların tam alan listesi ve kuralları: `docs/sozlesme.v1.md`.

## Döngü

1. `baslat` çağır, `kimlik` değerini sakla.
2. `surdur` çağır ve `bekliyor` alanına bak (aşağıdaki tablo).
3. `durum: bitti` gelince dur.

| `bekliyor` | anlamı | ajan ne yapar |
|---|---|---|
| `""` | `baslat` cevabı ya da kayıt bitti | `durum: bitti` yoksa `surdur` |
| `adim` | adım yürüdü, sırada yenisi var | hemen `surdur` |
| `kutu` | kişi cevabı bekleniyor | `sorular`ı kişiye ilet; `yh cevap` sonrası `surdur` |
| `kos` | koşu yürüyor | aralıklarla izle (aşağıda "Koşu sürerken") |
| `durdu` | koşu yürümüyor, maddeler bitmedi | `kos.son_cikis` değerini kişiye bildir; sık yoklama |

## Adımlar

`benzer` → `soru` → `arastir` → `kart` → `dogrula` → `yerlestir` → `kos`. JSON'daki `adim` SIRADAKİ adımdır.

- `arastir`, `kart`: başsız `claude -p` çalıştırır, uzun sürer. Oturum başına sınır `[arastirma] sure_sn` (varsayılan 600 sn);
  `arastir` iki oturum açabilir, çağıranın zaman aşımı buna göre seçilir.
- `arastir`: `[arastirma] ag = "sor"` (varsayılan) iken önce ağ sorusu kutuya düşer; yalnız "Evet…" ile başlayan cevap ağı
  açar. `izinli` sormadan açar, `kapali` hiç açmaz.
- `dogrula`: kart düşerse sorar: `Yeniden dene` (serbest metin de yeniden dener, metin modele not olur) ya da
  `Fikri havuza al`.
- `yerlestir`: alan kesin değilse ya da depolar ağdan doğrulanmadıysa sorar; cevap alan kodu ya da `Fikri havuza al`.
- `kos`: maddeleri koşuya devreder (`kos` kipi), sonraki çağrılar durumu döner.

- `soru`: `baslat --soru-turu` ile notta izi olmayan bilgiler (amaç, kabul, boyut, alan) kutudan tek tek sorulur; önceki
  kararla cevaplananlar sorulmaz. Kutu iki şık taşır: üçüncü cevap soru metninde yazar, serbest metin olarak verilir.
  Bayrak yoksa adım soru sormadan geçer; o zaman not metni amaç, kabul ölçütü ve boyutu kendisi söylemeli.

## JSON alanları

Her `baslat` / `surdur` cevabında:

| alan | tür | anlam |
|---|---|---|
| `kimlik` | metin | sürücü kaydı, `FS-0001` |
| `adim` | metin | sıradaki adım |
| `bekliyor` | metin | `""`, `adim`, `kutu`, `kos`, `durdu` |
| `sorular` | liste | `{kutu, soru, secenekler, oneri}`; `kos` adımında ayrıca `madde` |
| `sonraki_komut` | metin | `yh fikir surdur <kimlik> --json` |

Duruma göre eklenen:

| alan | ne zaman | içerik |
|---|---|---|
| `benzer` | `baslat` | en çok 5 `{fikir, durum, benzerlik}` |
| `adimlar` | `baslat` | adım adları, sırayla |
| `arastir` | araştırma bitti | `{fikir, merdiven, ag, bolumler, sure_sn, token, cikti}` |
| `kart` | kart yazıldı | `{fikir, bolumler, sure_sn, token, cikti}` |
| `dogrula` | doğrulama koştu | `{fikir, durum, eksik, uyari, dogrulanmadi}` |
| `yerlestir` | yerleşti | `{fikir, karar, alan, maddeler, …}`; `karar` `OTONOM` ya da `KISI` |
| `kos` | `kos` adımı | `{maddeler: [{kod, durum}], toplam, biten, calisiyor, son_cikis, devir}`; bitiş cevabında `devir` yok |
| `durum` | kayıt kapandı | yalnız `bitti` |
| `havuz` | fikir havuza alındı | `true` |

Madde `durum` değerleri: `bekliyor`, `suruyor`, `soru`, `engel`, `bitti`, `iptal`. Tanımadığın alanı yok say.

`yh kutu --json` v1 öncesi düz liste dönüyordu; okurken iki biçimi de kabul et (`docs/sozlesme.v1.md`). `sorular` listesinin kayıt alanları kanal sözleşmesindekilerle aynıdır ([kanal.md](kanal.md)): `kimlik` (`Q-…`), `proje`, `kok`,
`ajan`, `madde` (sürücü sorusunda `FS-…`), `soru`, `oneri`, `secenekler`, `serbest`, `zaman`, `durum`.

`yh cevap`: `<cevap>` şık numarası (`1`, `2`), şık metni ya da serbest metin.

## Soru türleri (P23)

Kutu kaydının `tur` alanı sorunun nereye gideceğini söyler; alanı olmayan eski kayıt `bitmis_hal` sayılır.

| `tur` | nereye gider | şart |
|---|---|---|
| `bitmis_hal` | kişiye (kutu + kanal) | en az iki seçenek ve bir öneri; yoksa `yh: …` hatası |
| `ara_adim` | kişiye GİTMEZ: maddenin ara kaydına "makul varsayılanı seç, gerekçeyi karar notuna yaz, geri alınabilir uygula" notu | `--dugum` |
| `geri_alinamaz` | her zaman kişiye; önceki karar, otonom kapsam ve vekil cevaplamaz | iki seçenek ve öneri |

İşçi ve ajan: `yh sor --kisiye "<soru>" --dugum <ID> --soru-turu ara_adim|bitmis_hal|geri_alinamaz …`. `ARA` cevabı
gelirse durma: varsayılanı uygula, gerekçeyi karar notuna yaz.

## Koşu sürerken

Koşu sürücüsü canlıyken `yh fikir surdur <kimlik> --json` yine tek satır JSON döner, ama salt durum verir: adım
yürütülmez, kuyruğa kayıt girmez, aralıklarla yinelenebilir.

| durum | cevap |
|---|---|
| kutu sorusu açık | `bekliyor: kutu`, `sorular` |
| `kos` adımı | `bekliyor: kos` (madde sorusu varsa `kutu`), `kos` alanı; maddeler bittiyse `durum: bitti` |
| öteki adımlar | `bekliyor: kos`, `ertelendi: true`; adım koşu bitince sonraki `surdur` ile yürür |

Öteki yazan komutlar (`yh fikir baslat` dahil) hemen çalışmaz: sıraya girer, stdout JSON DEĞİL şu satırdır ve çıkış kodu
0'dır:

```
kuyruğa alındı, sürücü bitince uygulanır (yh kos durum)
```

Koşu sürerken `baslat` çağırma: kimlik geri dönmez.

## Hata kodları

| çıkış | anlam | ajan ne yapar |
|---|---|---|
| 0 | başarılı (ya da kuyruğa alındı, yukarıda) | stdout'u oku |
| 2 | beklenen hata: stderr'de `yh: <ileti>`; yanlış komut yazımında kullanım metni | iletiyi kişiye bildir, aynı çağrıyı körlemesine yineleme |
| 1 ve diğer | beklenmeyen hata (yığın izi) | dur, çıktıyı sakla |

Ayrı hata numarası yoktur; ayrım ileti metnindendir. Sık iletiler:

| ileti (`yh: ` sonrası) | neden |
|---|---|
| `fikir notu boş: …` | `baslat` notsuz |
| `sürücü kaydı yok: <kimlik>` | yanlış kimlik ya da yanlış proje kökü |
| `araştırma <n> sn'de bitmedi` | model oturumu zaman aşımı |
| `claude çalıştırılamadı: …`, `claude hata kodu <n>`, `claude yanıtında sonuç yok` | başsız model çağrısı düştü |
| `araştırma yanıtı eksik: …`, `kart yanıtında bölüm yok` | model beklenen biçimi vermedi |
| `haritada alan yok: yerleştirilemez` | projede alan notu yok |
| `koşuya verilecek madde yok` | yerleşen madde bulunamadı |
| `kutu: <Q> yok`, `kutu: <Q> zaten kapalı` | yanlış ya da cevaplanmış soru |
| `kutu: cevap boş`, `kutu: şık numarası 1-2 olmalı: <n>` | geçersiz cevap |

Model hatasında kayıt aynı adımda kalır: sorun giderilince `surdur` o adımı yeniden dener.

## Sınırlar

- Kayıt `yol-haritasi/_durum/fikir_surucu/<kimlik>.json` dosyasındadır; ajan okuyabilir, yazmaz. Tek yol yh komutlarıdır.
- Dışa giden eylem (yayın, para, hesap, gönderim) bu yoldan onaylanmış sayılmaz; kendi onay sorusu vardır (`kos.md`).
- Not ve cevap metnine gizli değer (anahtar, parola) konmaz.
