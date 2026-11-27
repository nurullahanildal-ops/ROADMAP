---
tur: fikir
id: F-0012
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: XL
merdiven: 2
dogrulandi: evet
maddeler: mot-hrt-1, mot-hrt-1a, mot-hrt-1b, mot-hrt-1c, mot-hrt-1d, mot-hrt-2, mot-hrt-2a, mot-hrt-2b, mot-hrt-2c, mot-hrt-2d, mot-hrt-3, mot-hrt-3a, mot-hrt-3b, mot-hrt-3c, mot-hrt-3d, mot-hrt-4, mot-hrt-4a, mot-hrt-4b, mot-hrt-4c, mot-hrt-5, mot-hrt-5a, mot-hrt-5b, mot-hrt-5c, mot-hrt-1e, mot-hrt-1f, mot-hrt-3e, mot-hrt-3f
ilerleme: 27/27
uygulandi: 2026-11-28
---
# F-0012 Kendi harita: VS Code panelinde kokpit + yol, yeni kişi yönlendirilir

## Amaç

Haritaya bakan kişi projenin her ayrıntısını tek yerde görsün: nerede kaldık, sırada ne var, ondan beklenen, açık sorunlar, yolda çıkan hatalar ve dersler, kararlar, ne zaman ne bitti, bitiş tahmini. Harita Obsidian'a bağlı değil: VS Code panelinde (yoksa tarayıcıda) açılır; bilgi motorun ürettiği veriden gelir, token harcanmaz. Büyük projede de okunur kalır. yh'yi bilmeden kuran kişi ilk oturumda kendiliğinden yönlendirilir.

Kişinin sözü (2026-11-27): "Haritayı hiç beğenmedim. Obsidian kullanma sebebimiz ikinci beyin, yani token tasarrufu; buna gerek yoksa kendi haritamızı oluşturalım. Baktığımız zaman harita bize her detayı versin. Bilmeyen birisi bunu kurduktan sonra otomatik olarak yönlendirilmeli."

## Kabul

- Tek veri dosyası: motor `_durum/harita.json` yazar. İçinde şunlar var:
  - **Pano:** kaldığımız yer, son devir kartı, commit'lenmemiş iş, sıradaki 5 iş, kişiden beklenen kapı ve sorular, açık sorunlar ve engelledikleri maddeler, son dersler, bitiş tahmini.
  - **Yol:** kategori › alan › madde. Her maddede durum, sade satır, kabul, kanıt ve bağlı karar / ders / sorun.
  - Sorunlar (açık ve kapanan), dersler (belirti / sebep / çözüm), kararlar, zaman çizelgesi (günlere göre biten, açılan, reddedilen kanıt).
  - `yh uret` her durum değişikliğinde yeniler. Okuma kipinde yazılmaz (test).
- Büyük proje: 2000 maddelik örnek haritada veri ≤ 2 MB ve üretim ≤ 2 sn. Sayfa önce panoyu ve açık dalları çizer; biten dallar katlı gelir (test).
- Harita sayfası düz HTML + JS'dir; ağ ve dış bağımlılık yok (K-0072).
  - Üstte kokpit: nerede kaldık, sırada, senden beklenen, sorunlar, yolda çıkan hatalar, bitiş.
  - Altında tıklanır yol. Maddeye tıklayınca ayrıntı çekmecesi açılır: kabul, kanıt, bağlı karar / ders / sorun.
  - Arama ve süzgeç (durum, dal, kimlik), renk anahtarı, açık / koyu tema.
  - node sınaması (test).
- VS Code eklentisi düz JS'dir; derleme adımı ve npm bağımlılığı yok (K-0071).
  - `yh: Haritayı aç` komutu sayfayı panelde açar.
  - Veri dosyası ya da canlı koşu dosyası değişince panel kendiliğinden yenilenir; çalışan madde vurgulanır.
  - Tıklama madde, sorun, ders ya da karar notunu VS Code'da ilgili satırda açar.
  - Durum çubuğunda `yh %N · ▶ <madde>` görünür; tıklayınca harita açılır.
  - Test: sahte `vscode` modülüyle node sınaması.
- Paket: motor `.vsix`'i yalnız standart kitaplıkla (zipfile) üretir. `yh-kur` kurulumu kişiye sorar (`code --install-extension`); kaldırma yolu var (test: paket içeriği ve bildirim dosyası).
- VS Code dışı yedek: aynı sayfa veri gömülü olarak `yol-haritasi/Harita.html`'e yazılır; `yh harita` tarayıcıda açar. Açılamazsa adresi yazar, komut düşmez (test).
- İlk kurulum yönlendirmesi (K-0073):
  - SessionStart kancası ilk oturumu fark eder. 3 satır tanıtım, tek sonraki adım (yeni proje: "projeni anlat"; yarım proje: tarama) ve harita açılışı.
  - `.yolharitasi.toml` olmayan projede bir kez "yh kurulu değil, `/yh-kur`" der; aynı projede tekrarlamaz.
  - Eklentide VS Code "Başlarken" adımları var.
  - Haritada "Buradan başla" kutusu var (test).
- Obsidian isteğe bağlı:
  - Notlar md kalır, Obsidian'la açılabilir.
  - `yh-agac` eklentisi ve `Harita.canvas` varsayılan kurulumdan çıkar, yeni özellik almaz.
  - TASARIM §11 yeni haritaya göre yazılır. K-0067'nin yerine K-0071 geçer (test: kurulum listesi).
- Uçtan uca: boş örnek projede kurulum, karşılama, harita; bir madde bitince panel ve yedek sayfa yenilenir; `yh dogrula` temiz (test).
- Görsel deneme (kişi onayı): kişi haritaya bakıp nerede kaldığımızı, sıradaki işi, kendisinden bekleneni, açık sorunları ve yolda çıkan hataları söyleyebiliyor.

## Boyut gerekçesi

XL. Dört parça var: tek veri dosyası (5 kaynağı birleştiren toplayıcı), bağımsız harita sayfası, VS Code eklentisi (panel, izleyici, tıklama, durum çubuğu, Başlarken, paket) ve ilk kurulum yönlendirmesi. Bunlara Obsidian parçalarının varsayılandan çıkması ile belge değişikliği eklenir. Toplam 18 yaprak (5 üst madde). Veri kaynaklarının hepsi hazır, yeni veri modeli yok; yeni olan sunuş ve eklenti kabuğu.

## İç tarama

- `sunum.py`: `sunum()` kategori › alan › madde ağacını, durumu, sade satırı, yüzdeyi, kilometreyi ve şu anki maddeyi veriyor. Yol bölümünün temeli bu. Kabul, kanıt ve karar / ders / sorun bağları yok; eklenecek.
- `_durum/agac.json` ve `eklenti/yh-agac/main.js` (575 satır): düğüm çizimi, sürükleme, canlı vurgu (`kos_canli.json`). Obsidian API'sine bağlı. Çizim parçaları sayfaya taşınabilir ama yerleşim yeniden yazılır, çünkü kişi bu görünümü beğenmedi.
- `_durum/olaylar.jsonl` (1486 satır): `bitti` 207, `basla` 195, `bitti_reddi` 36, `sorun` 22, `sorun_kapandi` 22, `ders` 22, `karar` 76, `devir` 61. Zaman çizelgesi ve "yolda çıkan hatalar" buradan okunur, yeni olay gerekmez.
- `hafiza/` (17 ders): Belirti / Sebep / Çözüm / Nasıl yakalanır bölümleri sabit. Ders kartı doğrudan çekilir.
- `sorunlar/` (S-NNNN), `kararlar/` (K-NNNN), `_durum/devir.md`, `beyin.kaldigimiz_yer`, `gorunum.sayilar`: pano verisi hazır.
- `kanca.baslangic`: kaldığımız yeri ve sayıları zaten veriyor. `.yolharitasi.toml` yoksa hiçbir şey demiyor (`_kok` None), ilk oturumu da ayırt etmiyor. Yönlendirme buraya eklenir.
- `Roadmap.md`, `SIMDI.md`: düz md olarak kalır. Ajan ve terminal bunları okur; harita bunların yerine geçmez, onları özetler.
- `code` komutu bu makinede kurulu (`--install-extension` için).

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 2'de durdu: veri ve çizim parçaları projede var (basamak 1). Barındırma, panel, dosya izleme, durum çubuğu ve Başlarken adımları VS Code eklenti API'sinde hazır (basamak 2). Dış tarama gerekmez; ağ taraması yapılmadı.

## Sorgular

- iç: `yh sor benzer` (1 sorgu, sonuç yok); kod araması: `sunum`, `kaldigimiz_yer`, `baslangic`, `agac.json`, `kos_canli`; olay türü sayımı; `kararlar/` içinde "Obsidian" (K-0057, K-0061, K-0065, K-0067, K-0068).

## Seçilen yol

- Motor bütün bilgiyi tek veri dosyasında toplar. Sayfa yalnız çizer, eklenti yalnız barındırır; mantık ikilenmez ve token harcanmaz.
- Ana yer VS Code paneli (kişi önerisi, K-0071). Aynı sayfa VS Code dışında tarayıcıda açılan yedek dosya olur.
- Düzen kokpit + yol (K-0072).
- Yeni kişi ilk oturumda kancayla ve VS Code Başlarken adımlarıyla yönlendirilir (K-0073).
- Sıra: MOT-SRG bitince, yayından önce. Yayın bu işe bağlanır (K-0074).
- Obsidian isteğe bağlı kalır. `yh-agac` ve Canvas dondurulur.

## Neden hazırı değil

Genel görev / pano eklentileri yh'nin veri modelini bilmez: amaç zinciri, kapı, kanıt, sorun, ders ve karar bağları. Bu yüzden onlara uyarlamak, verimizi onların biçimine çevirmek demek. Obsidian'ın grafik, Canvas ve kendi `yh-agac` eklentimiz kişiyi Obsidian'a bağlıyor ve sorun, ders, karar ve devir bilgisini göstermiyor. Kişi görünümü de beğenmedi.

## Lisans

Yeni dış bağımlılık yok. Motor tarafı yalnız standart kitaplık. Eklenti düz JS; `vscode` modülünü çalışma anında VS Code verir. Paketleme `zipfile` ile yapılır. Lisans depo lisansı (MIT).

## Yapı taslağı

alan: MOT-HRT

- 1 Tek veri dosyası: pano, yol, sorunlar, dersler, kararlar, zaman çizelgesi tek dosyada (F-0012) | sade: Haritanın bütün bilgisi tek dosyada toplanır, her değişiklikte kendiliğinden yenilenir
  - 1a Pano verisi: kaldığımız yer, son devir, commit'lenmemiş iş, sıradaki 5, kişiden beklenen kapı ve soru, bitiş tahmini; uret yeniler, okuma kipinde yazılmaz (test) | sade: Nerede kaldık, sırada ne var ve kişiden ne beklendiği tek yerde
  - 1b Sorunlar ve yolda çıkan hatalar: açık / kapanan sorunlar ve engelledikleri maddeler, dersler (belirti, sebep, çözüm), reddedilen kanıtlar; madde bağları (test) | sade: Açık sorunlar ve yolda karşılaşılan hatalar dersleriyle birlikte görünür
  - 1c Kararlar ve zaman çizelgesi: kararlar (soru, cevap, bağlı madde), olay günlüğünden günlere göre biten / açılan / reddedilen (test) | sade: Hangi kararın neden verildiği ve ne zaman ne bittiği görünür
  - 1d Yol ve madde ayrıntısı: sunum verisi kabul, kanıt, bağlı karar / ders / sorun ile genişler; 2000 maddelik örnekte veri ≤ 2 MB, üretim ≤ 2 sn (test) | sade: Her işin kabulü, kanıtı ve bağlı notları açılır; büyük projede de hızlı
- 2 Harita sayfası: düz HTML + JS, kokpit + yol, ağsız (K-0072) | sade: Tek bakışta durum, altında tıklanır yol haritası
  - 2a Kokpit: nerede kaldık, sırada, senden beklenen, sorunlar, yolda çıkan hatalar, bitiş kutuları; node sınaması (test) | sade: Üstteki pano projenin anlık durumunu altı kutuda söyler
  - 2b Yol: dal şeritleri, ilerleme, Buradasın, biten dallar katlı; maddeye tıklayınca ayrıntı çekmecesi (test) | sade: Yol haritasında bulunduğumuz yer işaretli, her işe tıklanınca ayrıntısı açılır
  - 2c Arama ve süzgeç: durum, dal, kimlik; renk anahtarı; açık / koyu tema (test) | sade: Büyük projede aranan iş hemen bulunur
  - 2d VS Code dışı yedek: aynı sayfa veri gömülü Harita.html; yh harita tarayıcıda açar, açılamazsa adres yazar (test) | sade: VS Code kullanmayan kişi aynı haritayı tarayıcıda açar
- 3 VS Code eklentisi: düz JS, derleme ve npm bağımlılığı yok (K-0071) | sade: Harita VS Code içinde sohbetin yanında bir panelde durur
  - 3a Panel ve canlı yenileme: 'yh: Haritayı aç' komutu; veri ve canlı koşu dosyası izlenir, çalışan madde vurgulu; sahte vscode ile node sınaması (test) | sade: Harita iş ilerledikçe kendiliğinden güncellenir, çalışan iş yanıp söner
  - 3b Tıkla aç: madde, sorun, ders, karar notu VS Code'da ilgili satırda açılır (test) | sade: Haritadaki bir işe tıklayınca ilgili not doğru satırda açılır
  - 3c Durum çubuğu: yüzde ve şu anki madde; tıklayınca harita (test) | sade: Ekranın altında ilerleme ve şu anki iş hep görünür
  - 3d Paket ve kurulum: motor .vsix'i zipfile ile üretir; yh-kur kurulumu kişiye sorar (code --install-extension); kaldırma yolu (test) | sade: Eklenti tek komutla kurulur ve kaldırılır, kurmadan önce sorulur
- 4 İlk kurulum yönlendirmesi (K-0073) | sade: yh'yi bilmeden kuran kişi ilk açılışta adım adım yönlendirilir
  - 4a Karşılama: SessionStart kancası ilk oturumu fark eder; 3 satır tanıtım + tek sonraki adım (yeni / yarım proje) + harita açılır; kurulu olmayan projede bir kez /yh-kur önerisi (test) | sade: İlk oturumda yh kendini tanıtır ve yapılacak ilk adımı söyler
  - 4b VS Code Başlarken adımları: kur, projeni anlat, haritayı aç, /yh ile sür (test: bildirim dosyası) | sade: VS Code'un başlangıç sayfasında yh'nin kullanım adımları görünür
  - 4c Haritada Buradan başla kutusu: harita boşken ya da ilk günlerde komutlar ve ilk adım (test) | sade: Haritada yeni kişiye ne yapacağını söyleyen bir kutu durur
- 5 Geçiş ve deneme | sade: Eski Obsidian haritası isteğe bağlı kalır, yeni harita kişiyle denenir
  - 5a Obsidian isteğe bağlı: yh-agac ve Harita.canvas varsayılan kurulumdan çıkar, yeni özellik almaz; TASARIM §11 yeniden; K-0067 yerine K-0071 (test: kurulum listesi) | sade: Obsidian zorunlu olmaktan çıkar, isteyen yine kullanır
  - 5b Uçtan uca: boş örnek projede kurulum, karşılama, harita; madde bitince panel ve yedek yenilenir; dogrula temiz (test) | sade: Sıfırdan kurulumdan ilk biten işe kadar bütün akış sınanır
  - 5c Görsel deneme: kişi haritadan nerede kaldığımızı, sıradaki işi, kendisinden bekleneni, sorunları ve hataları söyleyebiliyorsa onay | sade: Kişi haritaya bakıp her şeyi anlayabiliyorsa iş biter

## Etki

- Harita Obsidian'dan bağımsız hale gelir. VS Code'da panel olarak, değilse tarayıcıda açılır.
- `Roadmap.md` ve `SIMDI.md` düz md olarak kalır; ajan ve terminal bunları okumaya devam eder.
- `yh-agac` ve `Harita.canvas` dondurulur.
- MOT-GOR-5f (eski görsel deneme) K-0070 onayıyla kapandı. Kişi aynı gün "hiç beğenmedim" dedi; yeni görsel deneme 5c'dir. MOT-GOR-2f (`yh-agac` grafiği denemesi) gereksiz kalır.
- SessionStart kancası `.yolharitasi.toml` olmayan projede de bir kez konuşur; tekrarı ~/.yolharitasi altındaki kayıtla önlenir.
- Yayın (YAY-HER-1) bu işe bağlanır, çünkü yeni kişinin yönlendirilmesi açık sürüm için şart.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-1e|MOT-HRT-1e]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-1f|MOT-HRT-1f]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-3e|MOT-HRT-3e]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-3f|MOT-HRT-3f]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-4a|MOT-HRT-4a]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-4c|MOT-HRT-4c]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-5a|MOT-HRT-5a]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-5b|MOT-HRT-5b]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-5c|MOT-HRT-5c]], [[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-5|MOT-HRT-5]], [[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-10|MOT-HRT-10]], [[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-11|MOT-HRT-11]], [[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-7|MOT-HRT-7]], [[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-8|MOT-HRT-8]], [[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-9|MOT-HRT-9]], [[Harita 4 — Projenin her ayrıntısını tek panelde görmek nerede kaldık#^mot-hrt-12|MOT-HRT-12]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-1a|MOT-HRT-1a]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-1b|MOT-HRT-1b]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-1c|MOT-HRT-1c]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-1d|MOT-HRT-1d]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-1|MOT-HRT-1]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-2a|MOT-HRT-2a]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-2b|MOT-HRT-2b]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-2c|MOT-HRT-2c]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-2d|MOT-HRT-2d]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-2|MOT-HRT-2]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-3a|MOT-HRT-3a]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-3b|MOT-HRT-3b]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-3c|MOT-HRT-3c]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-3d|MOT-HRT-3d]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-3|MOT-HRT-3]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-4b|MOT-HRT-4b]], [[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-4|MOT-HRT-4]]
<!-- /yh:baglar -->

## Ekler (K-0075, 2026-11-27)

- 1e Sağlık verisi: son yeşil test panoda.
- 1f Kilometre önerisi: durak yoksa motor önerir, kişiye bir kez sorulur.
- 3e Panelden kapı cevabı: onay / ret düğmesi, kanıta kişinin sözü.
- 3f Son bakışından beri şeridi + sürücü durunca VS Code bildirimi.
- Ayrı fikirler: hatadan derse otomatik, sürücü yazma kuyruğu.
