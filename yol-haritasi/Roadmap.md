# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%74 bitti** (151 / 203) · bitiş ~1 gün

▶ **Şimdi:** [[Bilgi katmanı ve görünüm 2#^mot-gor-5d|MOT-GOR-5d yh-agac eklentisi sunum görünümü (Harita.html yazılmaz, K-0067): soldan sağa yol (geçilen durak yeşil, Buradasın işareti, ilerisi gri), ana dal şeritleri, her madde; ana dala tıkla diğerleri hayalet (saydam), alt dala tıkla yalnız maddeleri; renk anahtarı, genel ve dal yüzdesi, sade satır üstte, kod yalnız üzerine gelince; var olan sürükleme, not açma, canlı vurgu korunur; obsidian:// adresiyle açılır (test: tests/js node sınaması)]] · Motor › Bilgi katmanı ve görünüm (2. parça) › 5 › 5d
**Sıradaki:** 2. [[Bilgi katmanı ve görünüm 2#^mot-gor-4f|MOT-GOR-4f]] · 3. [[Bilgi katmanı ve görünüm 2#^mot-gor-5e|MOT-GOR-5e]] · 4. [[Herkese açık sürüm#^yay-her-1d|YAY-HER-1d]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~1 gün · güven orta (160 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %76"]
  P --> K1["Eklenti %73"]
  P --> K2["Yayın %62"]
```

<details><summary>İşaretler</summary>

| Görünüm | Anlamı |
|---|---|
| ~~1a Başlık~~ | bitti |
| -- 1b Başlık · sıra 3 | yarım: başlandı, bitmedi |
| ★ 4 Başlık · sıra 12 | yeni (son 7 gün), sıraya girdi |
| ▶ 2 Başlık · sıra 1 | **şimdi**: kaldığımız yer |
| ❓ 2a Başlık | kişi kararı bekliyor |
| ⛔ 3 Başlık · sıra — | engelli (sorun notuna bağlı) |
| 5 Başlık · sıra 18 | bekliyor |

</details>

## İçindekiler

### Motor

- ~~[[Başlangıç hattı|Başlangıç hattı (1. parça)]]~~
- ~~[[Başlangıç hattı 2|Başlangıç hattı (2. parça)]]~~
- ~~[[Başlangıç hattı 3|Başlangıç hattı (3. parça)]]~~
- ~~[[Başlangıç hattı 4|Başlangıç hattı (4. parça)]]~~
- ~~[[Beyin ve devir|Beyin ve devir]]~~
- -- **[[Bilgi katmanı ve görünüm|Bilgi katmanı ve görünüm]]**
  - ~~[[Bilgi katmanı ve görünüm#^mot-gor-1|1 Y3 Bilgi katmanı + görünüm]]~~
  - -- [[Bilgi katmanı ve görünüm#^mot-gor-2|2 Soy ağacı grafiği: Obsidian'da grafik görünümü gibi yuvarlak, tıklanır, sürüklenir düğümler; yerleri soy ağacı gibi yukarıdan aşağı]] · sıra —
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2a|2a Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar]]~~
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2b|2b Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi]]~~
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2c|2c Grafik ekranı: eklenti dosyayı okuyup yuvarlak düğümleri ve üstten alta çizgileri çizer; yakınlaştırma, kaydırma, durum renkleri]]~~
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2d|2d Sürükleme ve tıklama: düğüm fareyle taşınır, çizgiler peşinden gelir; tıklayınca not açılır; üzerine gelince komşular vurgulanır; 'Düzenle' düğmesi ağaç yerleşimine döndürür]]~~
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2e|2e Kasaya kurulum: yh-kur eklentiyi projenin Obsidian kasasına koyar, var olan dosyaya dokunmaz; kurulum kişiye sorulur]]~~
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2f|2f Deneme: kişi grafiği bu depoda ve ikinci projenin kasasında açıp dener]] · sıra —
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2g|2g Canlı vurgu: eklenti _durum/kos_canli.json'u izler; çalışan düğüm yanıp söner, biten yeşile döner]]~~
  - ~~[[Bilgi katmanı ve görünüm#^mot-gor-3|3 yh-agac eklentisine kalıcı node sınaması: sahte obsidian + sahte DOM, tests altında; node yoksa atlanır]]~~
- -- **[[Bilgi katmanı ve görünüm 2|Bilgi katmanı ve görünüm (2. parça)]]**
  - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4|4 yh-yapilanlar: koşularda yapılanların sade dilde raporu (F-0011)]] · sıra 2
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4a|4a Koşu sınırı: kos sur başlarken kos_sur_basla olayı; son koşu aralığı = son başla..bitti ya da şimdiye; sohbet içi kos için ardışık kos_kaydet bloğu; eski günlükte önceki kos_sur_bitti'den sonrası (test)]] · sıra 10
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4b|4b yh yapilanlar [--tum] toplayıcı: biten maddeler + amaç zinciri (madde › üst › alan › kilometre amacı), kanıt özeti, sorunlar, kararlar, iptal / askı, kapanmayanlar, ilerleme; amaca göre gruplu (test)]] · sıra 11
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4c|4c Obsidian notu rapor/Yapılanlar.md ve Tüm yapılanlar.md: olgu bloğu kodun, sade anlatım bloğu ajanın ve korunur; terminal özeti en çok 10 satır (test)]] · sıra 12
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4d|4d Komut dosyaları yh-yapilanlar.md ve yh-tumyapilanlar.md: ne yapıldı / neden / ne kazandırdı; sade bölümde madde kodu, dosya yolu, fonksiyon adı yok, terim Sözlük.md'den (test: sade bölüm denetimi)]] · sıra 13
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4e|4e Uçtan uca: örnek kasada koşu sonrası iki komut, iki not güncel, dogrula temiz (test)]] · sıra 14
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-4f|4f Harita otomatik açılsın: yh-yapilanlar ve yh-tumyapilanlar sonunda yh-agac haritası Obsidian'da açılır (eklentinin obsidian:// adresi, K-0067); --acma ile kapanır; açılamazsa adres yazılır, komut düşmez (test)]] · sıra 2
  - -- [[Bilgi katmanı ve görünüm 2#^mot-gor-5|5 Sunum haritası: yh-agac eklentisi genişler + sade Harita.canvas, aynı veriden (K-0067); nerede olduğumuz ve ne kadar kaldığı renk, çizgi, işaretle okunur (F-0011)]] · sıra 1
    - ~~[[Bilgi katmanı ve görünüm 2#^mot-gor-5a|5a Sade satır: maddeye kalıcı sade:: alanı (tek satır, en çok 90 karakter, madde kodu / dosya yolu / fonksiyon adı yok); yh ekle --sade; fikir yerleştirme karttan alır; yh sade eksik listesi ve yh sade yaz; dogrula biçim denetimi (test)]]~~
    - ~~[[Bilgi katmanı ve görünüm 2#^mot-gor-5b|5b Ana dallar: projeye göre işlevsel kategoriler (örnek arayüz / işleyiş / veri / kurulum); alan → ana dal eşlemesi ayarda; ajan önerir, kişi bir kez onaylar; eşlemesiz yeni alan dogrula uyarısı (test)]]~~
    - ~~[[Bilgi katmanı ve görünüm 2#^mot-gor-5c|5c Sunum verisi: eklentinin okuduğu _durum/agac.json genişler: ana dal › alan › madde, durum, ilerleme, kilometre durağı, sade satır, bağımlılık, şu anki madde; uret ile yenilenir, eski alanlar korunur (test)]]~~
    - ▶ **[[Bilgi katmanı ve görünüm 2#^mot-gor-5d|5d yh-agac eklentisi sunum görünümü (Harita.html yazılmaz, K-0067): soldan sağa yol (geçilen durak yeşil, Buradasın işareti, ilerisi gri), ana dal şeritleri, her madde; ana dala tıkla diğerleri hayalet (saydam), alt dala tıkla yalnız maddeleri; renk anahtarı, genel ve dal yüzdesi, sade satır üstte, kod yalnız üzerine gelince; var olan sürükleme, not açma, canlı vurgu korunur; obsidian:// adresiyle açılır (test: tests/js node sınaması)]]** · sıra 1
    - ★ [[Bilgi katmanı ve görünüm 2#^mot-gor-5e|5e Harita.canvas sade özet: not kutuları yerine sade metin kutuları, yol düzeni, durum renkleri, ilerleme çubuğu, Buradasın işareti, renk anahtarı, bağımlılık okları; tek sıraya 5000 px yayılma yok (test: genişlik / yükseklik oranı)]] · sıra 3
    - ★ [[Bilgi katmanı ve görünüm 3#^mot-gor-5f|5f Görsel deneme: bu depoda iki harita üretilir, kişiye gösterilir; kişi nerede olduğumuzu ve ne kadar kaldığını haritadan söyleyebiliyorsa onay]] · sıra —
- **[[Bilgi katmanı ve görünüm 3|Bilgi katmanı ve görünüm (3. parça)]]**
- -- **[[Plan yürütücü|Plan yürütücü (1. parça)]]**
  - -- [[Plan yürütücü#^mot-kos-1|1 Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003)]] · sıra 15
    - ~~[[Plan yürütücü#^mot-kos-1a|1a Deney: Agent `model` ve `effort` alt ajanda uygulanıyor mu, alt ajan iç içe ajan çağırıyor mu; sonuç `reference/kos.md` girişine yazılır (ölçüm)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1b|1b `yh kos sonraki`: iş paketi ≤ 2 KB ya da DUR + neden; kapılar `sira.kapi(otomatik=True)` (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1c|1c `yh kos kaydet <ID>`: sonucu doğrular, deneme sayar, ikinci başarısızlıkta durur + sorun açar, efor +1 (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1d|1d Alt ajan sözleşmesi `reference/kos.md`: giriş paket, çıkış ≤ 5 satır, commit / push / ağ yok, yazma kapsamı maddenin dosyaları]]~~
    - ~~[[Plan yürütücü#^mot-kos-1e|1e `/yh-kos` komutu + SKILL.md orkestratör döngüsü; bağlam ≥ %70 → devir kartı ve dur]]~~
    - ~~[[Plan yürütücü#^mot-kos-1f|1f Durma toplu sorusu: kişi gereken maddeler tek turda (`yh sor bekleyen_sorular`) ve devamda zincir kaldığı yerden sürer (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1g|1g Kurulum: `kur_kullanici.py` genel, `yh-kur` proje bazlı `yh-kos` komutunu koyar; var olan dosyaya dokunmaz (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1h|1h Ölçüm: aynı 5 madde elle kart ile ve zincirle; ana sohbet baytı / madde karşılaştırması, TASARIM'a yazılır (ölçüm)]]~~
    - ★ [[Plan yürütücü#^mot-kos-1i|1i Uçtan uca: boş örnek projede kurulumdan plan sonuna zincir, kişi gözetiminde (kişi: …)]] · sıra 15
  - ~~[[Plan yürütücü#^mot-kos-2|2 kos: baglam.json /clear sonrası eski oturumdan kalıyor; SessionStart sıfırlasın ya da kos oturum kimliğini denetlesin]]~~ (iptal)
  - ★ [[Plan yürütücü#^mot-kos-3|3 kos: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durur; tek tur içinde ölçüm güncellenmez (yalnız Stop kancası yazar)]] · sıra 16
  - ★ [[Plan yürütücü#^mot-kos-4|4 yh-isci alt ajan tipi: sözleşme sistem isteminde, Agent istemi yalnız paket (~600 bayt)]] · sıra 17
  - ★ [[Plan yürütücü#^mot-kos-5|5 Orkestratör hafif modelde: /yh-kos komutu sonnet ile koşar, işi alt ajanlar yapar]] · sıra 18
  - ★ [[Plan yürütücü#^mot-kos-6|6 Alt ajan çıkışı tek satır; kanıt motorda (yh bitti), kaydet özeti kısalır]] · sıra 19
  - ★ [[Plan yürütücü#^mot-kos-7|7 Küçük maddeleri grupla: aynı alan + aynı model/efor + küçük boyut 2-3 madde tek alt ajana]] · sıra 20
  - ★ [[Plan yürütücü#^mot-kos-8|8 Kişi yokken onay: context-mode Agent istemini değiştiriyor, auto mod ilk çağrıyı onaylamıyor. Yerel eklenti yaması ([ctx:atla]) eklenti güncellemesinde kaybolur; yh saglik denetlesin]] · sıra 21
  - ★ [[Plan yürütücü#^mot-kos-9|9 Bağlam ölçümü abartılı: Stop kancası transcript JSONL baytını (meta + kanca yükü dahil) bağlam sayıyor; ince orkestratör %86 görünüp erken DUR alıyor]] · sıra 22
- -- **[[Plan yürütücü 2|Plan yürütücü (2. parça)]]**
  - ~~[[Plan yürütücü 2#^mot-kos-10|10 Gece sürücüsü: betik her madde için yeni bir Claude oturumu açar, işi yaptırır, sonucu kaydeder ve sıradakine geçer; ayrı yönetici sohbet ve bağlam eşiği kalmaz]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-11|11 Kişi yokken çalışma: soru sorulmaz; kişi ya da onay gereken madde beklemeye alınıp atlanır, zincir yapılabilecek başka maddeyle sürer; plan ilerleyebildiği kadar ilerler]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-12|12 Kullanım limiti (5 saatlik ve haftalık): herhangi biri %99'a varınca yeni madde başlatılmaz; kaldığı yer yh'a yazılır, rapor verilir, o limit sıfırlanınca sürücü aynı noktadan sürer]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-13|13 Gece dalı: kişi yokken yapılan iş ayrı bir dalda yürür, her madde ayrı commit olur, push yapılmaz; sabah kişi dalı inceleyip birleştirir]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-14|14 Yazma sınırı denetimi: alt ajan yalnız maddenin dosyalarına yazdı mı, motor sonucu kaydederken değişen dosyalara bakar]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-15|15 Model seçimi otomatik: /yh maddeyi efor kademesindeki modelle alt ajana verir (opus gerekiyorsa opus); /yh-agir kalkar, devir kartındaki model satırı yalnız bilgi]]~~
  - ★ [[Plan yürütücü 2#^mot-kos-16|16 Model kararı Claude'da: madde eklenirken (yh ekle, hat maddeler, fikir yerlestir) Claude zorluğu değerlendirip efor:: yazar; anahtar sözcük tablosu yalnız yedek]] · sıra 23
  - ~~[[Plan yürütücü 2#^mot-kos-17|17 Bağlam dolunca devret: /yh-kos kendi kendine /clear yapamaz; bağlam eşiğinde ya da DUR bağlamda kalan zinciri arka planda yh kos sur'a (her madde yeni claude -p oturumu) devreder, kişi izni ayarda]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-18|18 kos sur ana oturumun bağlamına bakmaz: her madde yeni claude -p oturumu, baglam.json yalnız /yh-kos'u durdurur]]~~
  - ~~[[Plan yürütücü 2#^mot-kos-19|19 kos sur soru açılınca durmaz: madde [?] kalır, zincir başka hazır maddeyle sürer; DUR yalnız hazır madde kalmayınca]]~~
- -- **[[Plan yürütücü 3|Plan yürütücü (3. parça)]]**
  - -- [[Plan yürütücü 3#^mot-kos-20|20 Kesintisiz kos: kişi yokken plan bitene ya da kişi gerekene kadar sürer (F-0005)]] · sıra 24
    - ~~[[Plan yürütücü 3#^mot-kos-20a|20a Bağlam ölçümü oturuma bağlı: sürücü alt oturumları (YH_KOS_SURUCU=1) baglam.json yazmaz; SessionStart yeni oturumda sıfırlar; MOT-KOS-3'ü kapatır (test)]]~~
    - ★ [[Plan yürütücü 3#^mot-kos-20b|20b Sürücü kendini tazeler: tur sonunda motor kodu değiştiyse kos sur yeni süreçte yeniden başlar, eski kodla sürmez (test)]] · sıra 24
    - ~~[[Plan yürütücü 3#^mot-kos-20c|20c Ölü sürücü: devret son kos_devret pid'i yaşamıyorsa kos_sur_bitti yazıp yeniden başlatır, --zorla gerekmez (test)]]~~
    - ★ [[Plan yürütücü 3#^mot-kos-20d|20d Uyku engeli: kos sur çalışırken Windows sistem uykusu SetThreadExecutionState ile engellenir, bitince bırakılır (test: sahte çağrı)]] · sıra 25
    - ★ [[Plan yürütücü 3#^mot-kos-20e|20e Telefon bildirimi: kos sur durunca ve soru açılınca ntfy konusuna kısa ileti; konu [kos] ntfy_konu, yoksa sessiz; ağ kişi onayıyla (test: sahte gönderici)]] · sıra 26
    - ★ [[Plan yürütücü 3#^mot-kos-20f|20f Hazır madde kalmayınca rapor + dur (K-0033): gece_raporu ilk satırı bekleyen soru sayısı ve ilk soru (test)]] · sıra 27
    - ★ [[Plan yürütücü 3#^mot-kos-20g|20g Kurulum eski komutu bildirir: kur_kullanici.py kurulu commands/yh*.md depodakinden farklıysa listeler, üstüne yazmaz (test)]] · sıra 28
  - -- [[Plan yürütücü 3#^mot-kos-21|21 Kos canlı durum: durum satırında hangi madde, kim yürütüyor, sürücü canlı mı (F-0008)]] · sıra 29
    - ~~[[Plan yürütücü 3#^mot-kos-21a|21a Canlı durum dosyası _durum/kos_canli.json: kos sonraki yazar (madde, model, yürütme yeri, başlangıç), kaydet temizler, sur pid ve son aracı yazar; bayatlık denetimi (test)]]~~
    - ★ [[Plan yürütücü 3#^mot-kos-21b|21b yh durum-satiri: statusLine için tek satır (kos ▶ madde · alt ajan model · süre · son araç / kos ✖ durdu / yh yüzde · sıradaki); ağ yok, hızlı (test)]] · sıra 29
    - ★ [[Plan yürütücü 3#^mot-kos-21c|21c Kurulum: kur_kullanici.py statusLine ayarını kişiye sorarak ekler, var olanın üstüne yazmaz (test)]] · sıra 30
    - ★ [[Plan yürütücü 3#^mot-kos-21d|21d yh kos durum aynı dosyayı kullanır: sürücü canlı mı, şu anki madde, süre (test)]] · sıra 31
  - -- [[Plan yürütücü 3#^mot-kos-22|22 Çok hesap: limit.json her hesabı ayrı tutar, biri dolunca kos öbür hesapla sürer]] · sıra 32
    - ~~[[Plan yürütücü 3#^mot-kos-22a|22a limit.json hesap başına: kayıt claude'a verilen CLAUDE_CONFIG_DIR'e bağlı (yoksa ~/.claude); etiket dizin adı, e-posta yazılmaz; eski düz biçim okunur, varsayılan hesaba taşınır]]~~
    - ~~[[Plan yürütücü 3#^mot-kos-22b|22b [kos] hesaplar ayarı: config dizin listesi; claude_calistir seçili hesabın CLAUDE_CONFIG_DIR'iyle başlatır; ayar yoksa bugünkü gibi tek hesap]]~~
    - ★ [[Plan yürütücü 3#^mot-kos-22c|22c Otomatik hesap geçişi: seçili hesap limit_esigi'ne gelince dolmamış öbür hesaba geçer (olay kos_hesap_gecis); hepsi doluysa en erken resetsAt'e kadar bekler]] · sıra 32
    - ★ [[Plan yürütücü 3#^mot-kos-22d|22d Görünür limit: kos durum, devir kartı ve gece raporu her hesabın 5 saat / hafta yüzdesini ve sıfırlanma saatini hesap etiketiyle yazar]] · sıra 33
- -- **[[Plan yürütücü 4|Plan yürütücü (4. parça)]]**
  - ~~[[Plan yürütücü 4#^mot-kos-23|23 Token tasarrufu: alt ajan / claude -p oturumu daha az okusun (ölçüm 2026-11-27: açılış ~45K token; büyük madde 62-102 çağrı, bağlam 150-178K, madde başına 7-14M girdi token)]]~~
  - ★ [[Plan yürütücü 4#^mot-kos-24|24 Küçük madde (tahmini 1–3 araç) zincire gitmesin: paket yürüt: bu sohbet seçer; MOT-KOS-1h ölçümü sabit zincir maliyeti 6–11 KB]] · sıra 34
- ~~[[Sinir ağı|Sinir ağı]]~~
- -- **[[Sorgu|Sorgu]]**
  - -- [[Sorgu#^mot-srg-1|1 yh-sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala; mekanik düzelt, anlamı kişiye sor (F-0009)]] · sıra 35
    - ★ [[Sorgu#^mot-srg-1a|1a Komut yüzeyi: yh sorgula tara|paket|bulgu|uygula|durum, commands/yh-sorgula.md, reference/sorgula.md, TASARIM §27]] · sıra 35
    - ★ [[Sorgu#^mot-srg-1b|1b Motor taraması: A–I geçişleri, önem, en çok 50 bulgu, _durum/sorgu.json + sorgu olayı (test)]] · sıra 36
    - ~~[[Sorgu#^mot-srg-1c|1c Anlam paketi + mercekler: yük taşıyan seçim ≤ 4 KB; amaç uyumu, ön-ölüm, varsayım saldırısı; alt ajan; kanıtsız bulgu düşer]]~~
    - ★ [[Sorgu#^mot-srg-1d|1d Yarım proje modu: 2d sonrası sorgu MOT-BAS-10'un 3 sorusunu çalıştırır; 2e ondan sonra]] · sıra 37
    - ★ [[Sorgu#^mot-srg-1e|1e Düzeltme: mekanik yama; anlam en çok 5 soru (Etki × Belirsizlik, önerili); yerine:: karar; bulundu:: madde; kisi:: karar (test)]] · sıra 38
    - ★ [[Sorgu#^mot-srg-1f|1f Tetikleme: hat sorgu aşaması + kapanış engeli; eşik / kilometre açılış önerisi (kanca); KRİTİK bulguda kos DUR (test)]] · sıra 39
    - ★ [[Sorgu#^mot-srg-1g|1g Skill algısı: SKILL.md kural + açıklama, niyet_bul sorgu niyeti (test)]] · sıra 40
    - ★ [[Sorgu#^mot-srg-1h|1h Uçtan uca: yanlış karar ekili örnek harita → bulgu, soru, yerine geçen karar, madde (test_uctan_uca); bu depoda kuru koşu, sonuç kişiye]] · sıra 41
- -- **[[Çekirdek|Çekirdek]]**
  - ~~[[Çekirdek#^mot-cek-1|1 Y1 Motor çekirdeği: ayrıştırıcı, ağ + döngü, sıralama, imleç, basla / bitti / iptal / ekle, sorun akışı, init + yazilim şablonu, kapılar, biçim sürümü, olay günlüğü, dogrula, SIMDI.md]]~~
  - ~~[[Çekirdek#^mot-cek-2|2 Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler]]~~
  - ★ [[Çekirdek#^mot-cek-3|3 Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur]] · sıra 42
  - ~~[[Çekirdek#^mot-cek-4|4 test_devir.test_kendi_haritasi düşüyor: gerçek harita 'Biten' satırı 'kanıt (test|commit|ölçüm|kişi)' yerine 'kanıt eklenti/…' (dosya kanıtı) gösteriyor]]~~
  - ~~[[Çekirdek#^mot-cek-5|5 Kanıtta başka depo commit'i: repo@sha biçimi (ör. RoadMapSkill@8b1326c, ikinci-proje@5f05105); şimdi her SHA yalnız bu depoda aranıyor]]~~
  - ~~[[Çekirdek#^mot-cek-6|6 Okuma komutları başka projede durum yazmasın: saglik / sor kaldigimiz_yer imleç (basla) ve harita üretimi yapıyor; keşif ve okuma kipinde salt okuma]]~~
  - ~~[[Çekirdek#^mot-cek-7|7 Kararsız test avı: ilk koşuda 265 testten 1'i error verdi, tekrar koşularda temiz; hangi test olduğu yakalanmadı]]~~
  - ★ [[Çekirdek#^mot-cek-8|8 Başlangıç hattı 1. madde (alt maddeleriyle 10 KB) bölünemiyor: ya 1a–1p yh yeniden tasi ile ayrı alana (üst bağı kopar) ya sınır istisnası; kişi karar verir]] · sıra 43
  - ~~[[Çekirdek#^mot-cek-9|9 Yayın › Herkese açık sürüm alan notu 14 KB > 8 KB: böl (1. madde büyük; MOT-CEK-3 kararına bağlı)]]~~
  - ~~[[Çekirdek#^mot-cek-10|10 olay.yaz Windows'ta PermissionError: başka süreç olaylar.jsonl'ı shutil.copy2 ile kopyalarken ekleme düşüyor (yarış denemesinde 300 kopyada 104); kısa yeniden deneme ya da paylaşımlı açılış]]~~
  - ~~[[Çekirdek#^mot-cek-11|11 Kalan kararsızlık: canlı _durum'da .tmp çalkalanırken 23 tam koşudan 1'i errors=1 verdi, çıktı kaydedilmediği için test yakalanmadı; koşu çıktısını dosyaya yazan tekrar düzeneği]]~~

### Eklenti

- -- **[[Eklenti ve kurulum|Eklenti ve kurulum]]**
  - ~~[[Eklenti ve kurulum#^ekl-kur-1|1 Y4 Eklenti + /yh + yh-kur + keşif]]~~
  - ~~[[Eklenti ve kurulum#^ekl-kur-2|2 Y8 Kademe 2–3 sürücüler (VS Code döngüsü, gece operatörü) + ikinci projenin DEV → fikir hattı]]~~ (iptal)
  - -- [[Eklenti ve kurulum#^ekl-kur-3|3 Çok proje / çok oturum: hangi kaldığımız yer (yer imi, seçim kuralı, ipucu, oturum başına [/], tam komut)]] · sıra 44
    - ~~[[Eklenti ve kurulum#^ekl-kur-3a|3a Yer imi: devir kartı ~/.yolharitasi/yerimleri.jsonl'e de yazılır (proje, madde, oturum, zaman, commit'lenmemiş sayısı); kaldigimiz_yer bütün projeleri görür]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-3b|3b Seçim kuralı: commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan; tek öneri + 'Diğer:' satırı]]~~
    - ★ [[Eklenti ve kurulum#^ekl-kur-3c|3c İpucu: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı> seçimi doğrudan yapar]] · sıra 44
    - ★ [[Eklenti ve kurulum#^ekl-kur-3d|3d Oturum başına tek [/]: [/] maddeye oturum kimliği; farklı alanda paralel, aynı alan / dosyada çakışma reddi; yalnız sahibi kapanmış iş devralınır]] · sıra 45
    - ★ [[Eklenti ve kurulum#^ekl-kur-3e|3e Devir kartı 'Yaz' satırı tam komut: /yh <ID>, başka projede /yh <proje>:<ID>]] · sıra 46
  - ★ [[Eklenti ve kurulum#^ekl-kur-4|4 Kod haritası src düzeni: PYTHONPATH kökü altındaki paketlerin içe aktarmaları çözülmüyor (motor/yolharitasi ← tests kenarı yok); son ek eşleşmesi]] · sıra 47

### Yayın

- -- **[[Herkese açık sürüm|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + quest3_kask "projeme kur" ile]] · sıra 4
    - ★ [[Herkese açık sürüm#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]] · sıra —
    - ~~[[Herkese açık sürüm#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ★ [[Herkese açık sürüm#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]] · sıra 4
    - ★ [[Herkese açık sürüm#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]] · sıra 5
    - ~~[[Herkese açık sürüm#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]] · sıra 6
    - ★ [[Herkese açık sürüm#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]] · sıra 7
    - ★ [[Herkese açık sürüm#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]] · sıra 8
    - ~~[[Herkese açık sürüm#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]] · sıra 9
    - ★ [[Herkese açık sürüm#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
- ~~[[Herkese açık sürüm 2|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3|Herkese açık sürüm (3. parça)]]~~

<!-- /yh:roadmap -->
