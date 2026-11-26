# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%52 bitti** (89 / 168) · bitiş ~1 gün

▶ **Şimdi:** [[Plan yürütücü#^mot-kos-23b|MOT-KOS-23b Hafif claude -p oturumu: claude_calistir --strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob ile başlatır ([kos] hafif = true varsayılan); --bare kullanılmaz (yalnız ANTHROPIC_API_KEY, abonelik girişi çalışmaz)]] · Motor › Plan yürütücü › 23 › 23b
**Sıradaki:** 2. [[Plan yürütücü#^mot-kos-23c|MOT-KOS-23c]] · 3. [[Plan yürütücü#^mot-kos-23d|MOT-KOS-23d]] · 4. [[Plan yürütücü#^mot-kos-23e|MOT-KOS-23e]]
**Bekleyen sorular (1):** [[Herkese açık sürüm#^yay-her-1k|YAY-HER-1k]]
**Açık sorunlar (1):** [[S-0018 YAY-HER-1k kişi onayı bekliyor (kapı kişi kategori|S-0018]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~2 gün · güven orta (97 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %49"]
  P --> K1["Eklenti %73"]
  P --> K2["Yayın %58"]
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

- -- **[[Başlangıç hattı|Başlangıç hattı]]**
  - ~~[[Başlangıç hattı#^mot-bas-1|1 Y8b Başlangıç hattı: fikirden soy ağacına, plan bitince kod (F-0001)]]~~
  - -- [[Başlangıç hattı#^mot-bas-2|2 Yarım proje hattı: koddan çıkar, yalnız boşluğu sor, dal başına kod kapısı (K-0006)]] · sıra 21
    - ★ [[Başlangıç hattı#^mot-bas-2a|2a Önce bak, dokunma: keşif (§22.2) + son commit, açık dal, commit'lenmemiş iş, STATE/JOURNAL notları + anlık görüntü]] · sıra 21
    - ★ [[Başlangıç hattı#^mot-bas-2b|2b Amacı geri çıkar: README / commit / notlardan tek cümle, kişi doğrular; istenen ↔ yapılmış farkı (sapma listesi)]] · sıra 22
    - ★ [[Başlangıç hattı#^mot-bas-2c|2c Taban: build + test kişi onayıyla bir kez; kırmızılar ilk sorun kayıtları]] · sıra 23
    - ~~[[Başlangıç hattı#^mot-bas-2d|2d Var olanı ağaca dök: klasör / manifestten ana dallar, biten tek satır, açık yaprak; koddan okunan kararlar 'verilmiş karar' (sorulmaz)]]~~
    - ★ [[Başlangıç hattı#^mot-bas-2e|2e Boşluk analizi: başlangıç hattı aşamalarıyla karşılaştır, yalnız eksikleri sor; çelişen öneride varsayılan mevcut karar + değişim maliyeti]] · sıra 24
    - ★ [[Başlangıç hattı#^mot-bas-2f|2f Yarım iş ayıklama: açık dal / TODO / yarım madde için bitir · dondur · at önerisi, tek turda; eski bağımlılık ve borç sorun olur]] · sıra 25
    - ★ [[Başlangıç hattı#^mot-bas-2g|2g Yeni sıra: önce kırığı onar, sonra en çok iş açan yarımı bitir, en son yeni dallar]] · sıra 26
    - ~~[[Başlangıç hattı#^mot-bas-2h|2h Dal başına kod kapısı: planı tam dalda kod sürer, eksik dalda bekler]]~~
    - ★ [[Başlangıç hattı#^mot-bas-2i|2i Uçtan uca deneme: quest3_kask (YAY-HER-1 ikinci proje), ilk devir kaldığımız yerden]] · sıra 27
  - ~~[[Başlangıç hattı#^mot-bas-3|3 Fazlı plan promptunu ayırma: faz = kilometre taşı, işler dallara, faz kapısı, kayıpsız kapsam]]~~
  - ★ [[Başlangıç hattı#^mot-bas-4|4 hat kur: kapanış aşamasındaki kisi:: onay yh dogrula uyarısı verir (karar | el | §8 bekler)]] · sıra 28
  - ★ [[Başlangıç hattı#^mot-bas-5|5 indirme aşaması erken kapanır: ilk kayıt kaydedilince başka kayıt yoksa aşama biter, sonra ekle reddedilir (kararlar gibi toplu kapanış)]] · sıra 29
  - ★ [[Başlangıç hattı#^mot-bas-6|6 hat skill: tek ortak sözcük (text, notes) ilgisiz skill'leri 0.33 ile eşler; İngilizce dur sözcüğü ve en az 2 kök eşiği]] · sıra 30
  - ★ [[Başlangıç hattı#^mot-bas-7|7 hat alan notu yeni projede hemen 8 KB sınırını aşar (dogrula uyarısı); hat maddeleri ayrı nota ya da kısa alanlar]] · sıra 31
  - ★ [[Başlangıç hattı#^mot-bas-8|8 amac_sorgusu soru + cevabı birleştirir: benzer kartı Amaç ve tasarım istemi okunaksız; yalnız cevaplar, ilki amaç]] · sıra 32
  - ★ [[Başlangıç hattı#^mot-bas-9|9 bitti [ ] iken yalnız plan kapısını denetler: kisi:: (karar / el) maddesi onaysız kapanır; kapı türüne göre karar]] · sıra 33
  - -- [[Başlangıç hattı#^mot-bas-10|10 Yarım projede mimari denetim: amaç ↔ mimari, backend, dosya yapısı; düzeltme maddeye, büyük değişiklik kişiye (F-0006)]] · sıra 6
    - ~~[[Başlangıç hattı#^mot-bas-10a|10a Amaç ↔ mimari: geri çıkarılan amaç (2b) + kod haritası (EKL-KUR-1f) ile mimari özet; daha iyi yöntem için benzer projeler (§21.2); gerekçeli öneri]]~~
    - ~~[[Başlangıç hattı#^mot-bas-10b|10b Backend denetimi: katmanlar, veri, API, hata ve test, gizli bilgi; her bulgu sorun ya da madde (bulundu::)]]~~
    - ★ [[Başlangıç hattı#^mot-bas-10c|10c Dosya yapısı: şablon çekirdeğiyle (MOT-BAS-1h) karşılaştır; gerekirse çekirdek önerisi (klasör iskeleti taslağı)]] · sıra 6
    - ★ [[Başlangıç hattı#^mot-bas-10d|10d Bulgular haritaya: küçük düzeltme doğrudan madde; büyük mimari değişiklik kisi:: karar kapısı + tek turda soru (ölçüt: dokunduğu alan / çekirdek klasör)]] · sıra 7
    - ★ [[Başlangıç hattı#^mot-bas-10e|10e Uçtan uca: örnek yarım projede 3 soru maddelere döner; boşluk analizi (2e) denetimden sonra (test_uctan_uca)]] · sıra 8
  - ★ [[Başlangıç hattı#^mot-bas-11|11 Birden çok açık hat: aşama komutları (dallar / maddeler / kapanis) ilk açık hattı seçer; iki kısa hat aynı anda açıkken hat seçimi (--hat <ID>)]] · sıra 34
  - ★ [[Başlangıç hattı#^mot-bas-12|12 yh kapsam: ice:: yarim:… / denetim:… anahtarlı maddeler [[ice]] kaynağı olmadığı için 'kaynakta yok (kapandı)' sayılıyor; kaynagi_kapanan yalnız [[ice]] birim anahtarlarına baksın]] · sıra 35
- -- **[[Beyin ve devir|Beyin ve devir]]**
  - ~~[[Beyin ve devir#^mot-bey-1|1 Y2 Beyin + devir + dosya + fikir hattı]]~~
  - ~~[[Beyin ve devir#^mot-bey-2|2 Ürün hafızası: dersler depo içinde, BEYİN isteğe bağlı (F-0002)]]~~
  - ★ [[Beyin ve devir#^mot-bey-3|3 test_devir.test_kendi_haritasi gerçek olay günlüğüne bağlı: son Biten kanıtı 'test|commit|ölçüm|kişi' ile başlamazsa kırılır (YAY-HER-2i 'motor/…' kanıtı kırdı); kanıt sınıfından denetle]] · sıra 36
  - ★ [[Beyin ve devir#^mot-bey-4|4 Fikir süreci: plan mode'da araştır, sor, onaydan sonra dallara ve maddelere böl (F-0007)]] · sıra 37
    - ★ [[Beyin ve devir#^mot-bey-4a|4a /yh-fikir plan mode'a girer: benzer, merdiven ve soru turu salt okuma; yazım onaydan sonra (commands/yh-fikir.md, reference/fikir.md, TASARIM §21)]] · sıra 37
    - ★ [[Beyin ve devir#^mot-bey-4b|4b Çok işli not bölünür: her iş ayrı fikir ya da var olan maddeye ek; bölme kişiye tek soru]] · sıra 38
    - ★ [[Beyin ve devir#^mot-bey-4c|4c Yapı taslağı zorunlu: alan › madde › alt madde; fikir dogrula alt maddesiz taslağı reddeder (test)]] · sıra 39
    - ★ [[Beyin ve devir#^mot-bey-4d|4d Araştırmadan sonra son soru turu: bulgular seçenek olur (kullan / uyarla / kendimiz), en çok 4 soru]] · sıra 40
    - ★ [[Beyin ve devir#^mot-bey-4e|4e Görünürlük: yh sor fikirler yerleştiği maddeleri ve ilerlemeyi (k/n bitti) basar; /yh-fikir sonu da (test)]] · sıra 41
- -- **[[Bilgi katmanı ve görünüm|Bilgi katmanı ve görünüm]]**
  - ~~[[Bilgi katmanı ve görünüm#^mot-gor-1|1 Y3 Bilgi katmanı + görünüm]]~~
  - -- [[Bilgi katmanı ve görünüm#^mot-gor-2|2 Soy ağacı grafiği: Obsidian'da grafik görünümü gibi yuvarlak, tıklanır, sürüklenir düğümler; yerleri soy ağacı gibi yukarıdan aşağı]] · sıra 9
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2a|2a Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar]] · sıra 9
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2b|2b Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi]] · sıra 10
    - ~~[[Bilgi katmanı ve görünüm#^mot-gor-2c|2c Grafik ekranı: eklenti dosyayı okuyup yuvarlak düğümleri ve üstten alta çizgileri çizer; yakınlaştırma, kaydırma, durum renkleri]]~~
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2d|2d Sürükleme ve tıklama: düğüm fareyle taşınır, çizgiler peşinden gelir; tıklayınca not açılır; üzerine gelince komşular vurgulanır; 'Düzenle' düğmesi ağaç yerleşimine döndürür]] · sıra 11
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2e|2e Kasaya kurulum: yh-kur eklentiyi projenin Obsidian kasasına koyar, var olan dosyaya dokunmaz; kurulum kişiye sorulur]] · sıra 12
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2f|2f Deneme: kişi grafiği bu depoda ve ikinci projenin kasasında açıp dener]] · sıra —
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2g|2g Canlı vurgu: eklenti _durum/kos_canli.json'u izler; çalışan düğüm yanıp söner, biten yeşile döner]] · sıra 13
  - ★ [[Bilgi katmanı ve görünüm#^mot-gor-3|3 yh-agac eklentisine kalıcı node sınaması: sahte obsidian + sahte DOM, tests altında; node yoksa atlanır]] · sıra 42
- -- **[[Plan yürütücü|Plan yürütücü]]**
  - -- [[Plan yürütücü#^mot-kos-1|1 Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003)]] · sıra 43
    - ~~[[Plan yürütücü#^mot-kos-1a|1a Deney: Agent `model` ve `effort` alt ajanda uygulanıyor mu, alt ajan iç içe ajan çağırıyor mu; sonuç `reference/kos.md` girişine yazılır (ölçüm)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1b|1b `yh kos sonraki`: iş paketi ≤ 2 KB ya da DUR + neden; kapılar `sira.kapi(otomatik=True)` (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1c|1c `yh kos kaydet <ID>`: sonucu doğrular, deneme sayar, ikinci başarısızlıkta durur + sorun açar, efor +1 (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1d|1d Alt ajan sözleşmesi `reference/kos.md`: giriş paket, çıkış ≤ 5 satır, commit / push / ağ yok, yazma kapsamı maddenin dosyaları]]~~
    - ~~[[Plan yürütücü#^mot-kos-1e|1e `/yh-kos` komutu + SKILL.md orkestratör döngüsü; bağlam ≥ %70 → devir kartı ve dur]]~~
    - ~~[[Plan yürütücü#^mot-kos-1f|1f Durma toplu sorusu: kişi gereken maddeler tek turda (`yh sor bekleyen_sorular`) ve devamda zincir kaldığı yerden sürer (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1g|1g Kurulum: `kur_kullanici.py` genel, `yh-kur` proje bazlı `yh-kos` komutunu koyar; var olan dosyaya dokunmaz (test)]]~~
    - ★ [[Plan yürütücü#^mot-kos-1h|1h Ölçüm: aynı 5 madde elle kart ile ve zincirle; ana sohbet baytı / madde karşılaştırması, TASARIM'a yazılır (ölçüm)]] · sıra 43
    - ★ [[Plan yürütücü#^mot-kos-1i|1i Uçtan uca: boş örnek projede kurulumdan plan sonuna zincir, kişi gözetiminde (kişi: …)]] · sıra 44
  - ~~[[Plan yürütücü#^mot-kos-2|2 kos: baglam.json /clear sonrası eski oturumdan kalıyor; SessionStart sıfırlasın ya da kos oturum kimliğini denetlesin]]~~ (iptal)
  - ★ [[Plan yürütücü#^mot-kos-3|3 kos: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durur; tek tur içinde ölçüm güncellenmez (yalnız Stop kancası yazar)]] · sıra 45
  - ★ [[Plan yürütücü#^mot-kos-4|4 yh-isci alt ajan tipi: sözleşme sistem isteminde, Agent istemi yalnız paket (~600 bayt)]] · sıra 46
  - ★ [[Plan yürütücü#^mot-kos-5|5 Orkestratör hafif modelde: /yh-kos komutu sonnet ile koşar, işi alt ajanlar yapar]] · sıra 47
  - ★ [[Plan yürütücü#^mot-kos-6|6 Alt ajan çıkışı tek satır; kanıt motorda (yh bitti), kaydet özeti kısalır]] · sıra 48
  - ★ [[Plan yürütücü#^mot-kos-7|7 Küçük maddeleri grupla: aynı alan + aynı model/efor + küçük boyut 2-3 madde tek alt ajana]] · sıra 49
  - ★ [[Plan yürütücü#^mot-kos-8|8 Kişi yokken onay: context-mode Agent istemini değiştiriyor, auto mod ilk çağrıyı onaylamıyor. Yerel eklenti yaması ([ctx:atla]) eklenti güncellemesinde kaybolur; yh saglik denetlesin]] · sıra 50
  - ★ [[Plan yürütücü#^mot-kos-9|9 Bağlam ölçümü abartılı: Stop kancası transcript JSONL baytını (meta + kanca yükü dahil) bağlam sayıyor; ince orkestratör %86 görünüp erken DUR alıyor]] · sıra 51
  - ~~[[Plan yürütücü#^mot-kos-10|10 Gece sürücüsü: betik her madde için yeni bir Claude oturumu açar, işi yaptırır, sonucu kaydeder ve sıradakine geçer; ayrı yönetici sohbet ve bağlam eşiği kalmaz]]~~
  - ~~[[Plan yürütücü#^mot-kos-11|11 Kişi yokken çalışma: soru sorulmaz; kişi ya da onay gereken madde beklemeye alınıp atlanır, zincir yapılabilecek başka maddeyle sürer; plan ilerleyebildiği kadar ilerler]]~~
  - ~~[[Plan yürütücü#^mot-kos-12|12 Kullanım limiti (5 saatlik ve haftalık): herhangi biri %99'a varınca yeni madde başlatılmaz; kaldığı yer yh'a yazılır, rapor verilir, o limit sıfırlanınca sürücü aynı noktadan sürer]]~~
  - ~~[[Plan yürütücü#^mot-kos-13|13 Gece dalı: kişi yokken yapılan iş ayrı bir dalda yürür, her madde ayrı commit olur, push yapılmaz; sabah kişi dalı inceleyip birleştirir]]~~
  - ~~[[Plan yürütücü#^mot-kos-14|14 Yazma sınırı denetimi: alt ajan yalnız maddenin dosyalarına yazdı mı, motor sonucu kaydederken değişen dosyalara bakar]]~~
  - ~~[[Plan yürütücü#^mot-kos-15|15 Model seçimi otomatik: /yh maddeyi efor kademesindeki modelle alt ajana verir (opus gerekiyorsa opus); /yh-agir kalkar, devir kartındaki model satırı yalnız bilgi]]~~
  - ★ [[Plan yürütücü#^mot-kos-16|16 Model kararı Claude'da: madde eklenirken (yh ekle, hat maddeler, fikir yerlestir) Claude zorluğu değerlendirip efor:: yazar; anahtar sözcük tablosu yalnız yedek]] · sıra 52
  - ~~[[Plan yürütücü#^mot-kos-17|17 Bağlam dolunca devret: /yh-kos kendi kendine /clear yapamaz; bağlam eşiğinde ya da DUR bağlamda kalan zinciri arka planda yh kos sur'a (her madde yeni claude -p oturumu) devreder, kişi izni ayarda]]~~
  - ~~[[Plan yürütücü#^mot-kos-18|18 kos sur ana oturumun bağlamına bakmaz: her madde yeni claude -p oturumu, baglam.json yalnız /yh-kos'u durdurur]]~~
  - ~~[[Plan yürütücü#^mot-kos-19|19 kos sur soru açılınca durmaz: madde [?] kalır, zincir başka hazır maddeyle sürer; DUR yalnız hazır madde kalmayınca]]~~
  - -- [[Plan yürütücü#^mot-kos-20|20 Kesintisiz kos: kişi yokken plan bitene ya da kişi gerekene kadar sürer (F-0005)]] · sıra 53
    - ~~[[Plan yürütücü#^mot-kos-20a|20a Bağlam ölçümü oturuma bağlı: sürücü alt oturumları (YH_KOS_SURUCU=1) baglam.json yazmaz; SessionStart yeni oturumda sıfırlar; MOT-KOS-3'ü kapatır (test)]]~~
    - ★ [[Plan yürütücü#^mot-kos-20b|20b Sürücü kendini tazeler: tur sonunda motor kodu değiştiyse kos sur yeni süreçte yeniden başlar, eski kodla sürmez (test)]] · sıra 53
    - ~~[[Plan yürütücü#^mot-kos-20c|20c Ölü sürücü: devret son kos_devret pid'i yaşamıyorsa kos_sur_bitti yazıp yeniden başlatır, --zorla gerekmez (test)]]~~
    - ★ [[Plan yürütücü#^mot-kos-20d|20d Uyku engeli: kos sur çalışırken Windows sistem uykusu SetThreadExecutionState ile engellenir, bitince bırakılır (test: sahte çağrı)]] · sıra 54
    - ★ [[Plan yürütücü#^mot-kos-20e|20e Telefon bildirimi: kos sur durunca ve soru açılınca ntfy konusuna kısa ileti; konu [kos] ntfy_konu, yoksa sessiz; ağ kişi onayıyla (test: sahte gönderici)]] · sıra 55
    - ★ [[Plan yürütücü#^mot-kos-20f|20f Hazır madde kalmayınca rapor + dur (K-0033): gece_raporu ilk satırı bekleyen soru sayısı ve ilk soru (test)]] · sıra 56
    - ★ [[Plan yürütücü#^mot-kos-20g|20g Kurulum eski komutu bildirir: kur_kullanici.py kurulu commands/yh*.md depodakinden farklıysa listeler, üstüne yazmaz (test)]] · sıra 57
  - -- [[Plan yürütücü#^mot-kos-21|21 Kos canlı durum: durum satırında hangi madde, kim yürütüyor, sürücü canlı mı (F-0008)]] · sıra 58
    - ~~[[Plan yürütücü#^mot-kos-21a|21a Canlı durum dosyası _durum/kos_canli.json: kos sonraki yazar (madde, model, yürütme yeri, başlangıç), kaydet temizler, sur pid ve son aracı yazar; bayatlık denetimi (test)]]~~
    - ★ [[Plan yürütücü#^mot-kos-21b|21b yh durum-satiri: statusLine için tek satır (kos ▶ madde · alt ajan model · süre · son araç / kos ✖ durdu / yh yüzde · sıradaki); ağ yok, hızlı (test)]] · sıra 58
    - ★ [[Plan yürütücü#^mot-kos-21c|21c Kurulum: kur_kullanici.py statusLine ayarını kişiye sorarak ekler, var olanın üstüne yazmaz (test)]] · sıra 59
    - ★ [[Plan yürütücü#^mot-kos-21d|21d yh kos durum aynı dosyayı kullanır: sürücü canlı mı, şu anki madde, süre (test)]] · sıra 60
  - -- [[Plan yürütücü#^mot-kos-22|22 Çok hesap: limit.json her hesabı ayrı tutar, biri dolunca kos öbür hesapla sürer]] · sıra 61
    - ~~[[Plan yürütücü#^mot-kos-22a|22a limit.json hesap başına: kayıt claude'a verilen CLAUDE_CONFIG_DIR'e bağlı (yoksa ~/.claude); etiket dizin adı, e-posta yazılmaz; eski düz biçim okunur, varsayılan hesaba taşınır]]~~
    - ~~[[Plan yürütücü#^mot-kos-22b|22b [kos] hesaplar ayarı: config dizin listesi; claude_calistir seçili hesabın CLAUDE_CONFIG_DIR'iyle başlatır; ayar yoksa bugünkü gibi tek hesap]]~~
    - ★ [[Plan yürütücü#^mot-kos-22c|22c Otomatik hesap geçişi: seçili hesap limit_esigi'ne gelince dolmamış öbür hesaba geçer (olay kos_hesap_gecis); hepsi doluysa en erken resetsAt'e kadar bekler]] · sıra 61
    - ★ [[Plan yürütücü#^mot-kos-22d|22d Görünür limit: kos durum, devir kartı ve gece raporu her hesabın 5 saat / hafta yüzdesini ve sıfırlanma saatini hesap etiketiyle yazar]] · sıra 62
  - -- [[Plan yürütücü#^mot-kos-23|23 Token tasarrufu: alt ajan / claude -p oturumu daha az okusun (ölçüm 2026-11-27: açılış ~45K token; büyük madde 62-102 çağrı, bağlam 150-178K, madde başına 7-14M girdi token)]] · sıra 1
    - ~~[[Plan yürütücü#^mot-kos-23a|23a Ölçüm: kos kaydet madde başına araç çağrısı sayısını ve toplam girdi token'ını (input + cache okuma + cache yazma) olaya yazar; kos durum ve gece raporu gösterir]]~~
    - ▶ **[[Plan yürütücü#^mot-kos-23b|23b Hafif claude -p oturumu: claude_calistir --strict-mcp-config --disable-slash-commands --tools Read,Edit,Write,Bash,Grep,Glob ile başlatır ([kos] hafif = true varsayılan); --bare kullanılmaz (yalnız ANTHROPIC_API_KEY, abonelik girişi çalışmaz)]]** · sıra 1
    - ★ [[Plan yürütücü#^mot-kos-23c|23c Okuma kuralları sözleşmede: fikir / alan notu cat edilmez (yh goster); önce grep -n, sonra en çok 60 satır sed; 300 satırdan büyük dosya bütün okunmaz; test çıktısı -q | tail -20]] · sıra 2
    - ★ [[Plan yürütücü#^mot-kos-23d|23d Paket bağlamı motordan: kos sonraki paketine ilgili TASARIM § özeti, kod haritasından maddenin dosyalarındaki fonksiyonların dosya:satır yerleri ve kaynak fikrin kısa özeti girer; alt ajan keşif okuması yapmaz]] · sıra 3
    - ★ [[Plan yürütücü#^mot-kos-23e|23e Büyük madde önce bölünür: boyut:: L ya da 23a ölçümünde 25 çağrıyı aşmış türdeki yaprak madde için kos sonraki önce 'böl' paketi verir (alt ajan yalnız a/b/c alt maddeleri yazar, kod yazmaz), sonra alt maddeler sürer]] · sıra 4
    - ★ [[Plan yürütücü#^mot-kos-23f|23f Sıcak tekrar: sohbet içi zincirde TEKRAR geldi ve model değişmiyorsa yeni alt ajan açılmaz, SendMessage ile aynı ajana devam edilir (dosyaları yeniden okumaz); model değişiyorsa yeni ajan]] · sıra 5
- -- **[[Sorgu|Sorgu]]**
  - -- [[Sorgu#^mot-srg-1|1 yh-sorgula: yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala; mekanik düzelt, anlamı kişiye sor (F-0009)]] · sıra 63
    - ★ [[Sorgu#^mot-srg-1a|1a Komut yüzeyi: yh sorgula tara|paket|bulgu|uygula|durum, commands/yh-sorgula.md, reference/sorgula.md, TASARIM §27]] · sıra 63
    - ★ [[Sorgu#^mot-srg-1b|1b Motor taraması: A–I geçişleri, önem, en çok 50 bulgu, _durum/sorgu.json + sorgu olayı (test)]] · sıra 64
    - ~~[[Sorgu#^mot-srg-1c|1c Anlam paketi + mercekler: yük taşıyan seçim ≤ 4 KB; amaç uyumu, ön-ölüm, varsayım saldırısı; alt ajan; kanıtsız bulgu düşer]]~~
    - ★ [[Sorgu#^mot-srg-1d|1d Yarım proje modu: 2d sonrası sorgu MOT-BAS-10'un 3 sorusunu çalıştırır; 2e ondan sonra]] · sıra 65
    - ★ [[Sorgu#^mot-srg-1e|1e Düzeltme: mekanik yama; anlam en çok 5 soru (Etki × Belirsizlik, önerili); yerine:: karar; bulundu:: madde; kisi:: karar (test)]] · sıra 66
    - ★ [[Sorgu#^mot-srg-1f|1f Tetikleme: hat sorgu aşaması + kapanış engeli; eşik / kilometre açılış önerisi (kanca); KRİTİK bulguda kos DUR (test)]] · sıra 67
    - ★ [[Sorgu#^mot-srg-1g|1g Skill algısı: SKILL.md kural + açıklama, niyet_bul sorgu niyeti (test)]] · sıra 68
    - ★ [[Sorgu#^mot-srg-1h|1h Uçtan uca: yanlış karar ekili örnek harita → bulgu, soru, yerine geçen karar, madde (test_uctan_uca); bu depoda kuru koşu, sonuç kişiye]] · sıra 69
- -- **[[Çekirdek|Çekirdek]]**
  - ~~[[Çekirdek#^mot-cek-1|1 Y1 Motor çekirdeği: ayrıştırıcı, ağ + döngü, sıralama, imleç, basla / bitti / iptal / ekle, sorun akışı, init + yazilim şablonu, kapılar, biçim sürümü, olay günlüğü, dogrula, SIMDI.md]]~~
  - ★ [[Çekirdek#^mot-cek-2|2 Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler]] · sıra 20
  - ★ [[Çekirdek#^mot-cek-3|3 Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur]] · sıra 70

### Eklenti

- -- **[[Eklenti ve kurulum|Eklenti ve kurulum]]**
  - ~~[[Eklenti ve kurulum#^ekl-kur-1|1 Y4 Eklenti + /yh + yh-kur + keşif]]~~
  - ~~[[Eklenti ve kurulum#^ekl-kur-2|2 Y8 Kademe 2–3 sürücüler (VS Code döngüsü, gece operatörü) + ikinci projenin DEV → fikir hattı]]~~ (iptal)
  - -- [[Eklenti ve kurulum#^ekl-kur-3|3 Çok proje / çok oturum: hangi kaldığımız yer (yer imi, seçim kuralı, ipucu, oturum başına [/], tam komut)]] · sıra 71
    - ~~[[Eklenti ve kurulum#^ekl-kur-3a|3a Yer imi: devir kartı ~/.yolharitasi/yerimleri.jsonl'e de yazılır (proje, madde, oturum, zaman, commit'lenmemiş sayısı); kaldigimiz_yer bütün projeleri görür]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-3b|3b Seçim kuralı: commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan; tek öneri + 'Diğer:' satırı]]~~
    - ★ [[Eklenti ve kurulum#^ekl-kur-3c|3c İpucu: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı> seçimi doğrudan yapar]] · sıra 71
    - ★ [[Eklenti ve kurulum#^ekl-kur-3d|3d Oturum başına tek [/]: [/] maddeye oturum kimliği; farklı alanda paralel, aynı alan / dosyada çakışma reddi; yalnız sahibi kapanmış iş devralınır]] · sıra 72
    - ★ [[Eklenti ve kurulum#^ekl-kur-3e|3e Devir kartı 'Yaz' satırı tam komut: /yh <ID>, başka projede /yh <proje>:<ID>]] · sıra 73
  - ★ [[Eklenti ve kurulum#^ekl-kur-4|4 Kod haritası src düzeni: PYTHONPATH kökü altındaki paketlerin içe aktarmaları çözülmüyor (motor/yolharitasi ← tests kenarı yok); son ek eşleşmesi]] · sıra 74

### Yayın

- -- **[[Herkese açık sürüm|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + quest3_kask "projeme kur" ile]] · sıra 14
    - ★ [[Herkese açık sürüm#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]] · sıra —
    - ~~[[Herkese açık sürüm#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ★ [[Herkese açık sürüm#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]] · sıra 14
    - ★ [[Herkese açık sürüm#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]] · sıra 15
    - ~~[[Herkese açık sürüm#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]] · sıra 16
    - ★ [[Herkese açık sürüm#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]] · sıra 17
    - ★ [[Herkese açık sürüm#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]] · sıra 18
    - ~~[[Herkese açık sürüm#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ❓ [[Herkese açık sürüm#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]]
    - ★ [[Herkese açık sürüm#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
  - ~~[[Herkese açık sürüm#^yay-her-2|2 ikinci projeyi repodan tamamen çıkar; yh kendi başına Claude skill'i (F-0004)]]~~
  - ★ [[Herkese açık sürüm#^yay-her-3|3 Yeni temiz repo (K-0018): yetenek bitince tek temiz commit; aynı sürüm ikinci projeye temiz commitle kurulur, ikinci proje /yh ile sürer]] · sıra 19
  - ~~[[Herkese açık sürüm#^yay-her-4|4 baglayicilar/<proje>/ klasörü ve .yolharitasi.toml eski motor adı genel adaptör adına çevrilir (TASARIM artık dosya-adaptörü diyor)]]~~
  - ~~[[Herkese açık sürüm#^yay-her-5|5 Kasada kalan proje adı geçişleri (46: madde başlıkları, kanıtlar, Roadmap, _durum) genel ada; bekçi testi kasayı da kapsar (K-0020)]]~~
  - ~~[[Herkese açık sürüm#^yay-her-6|6 Kasa bekçisi kırmızı: K-0031 karar notunun cevabında yasak proje adı geçiyor (test_kasa_temiz.test_ad_yok)]]~~

<!-- /yh:roadmap -->
