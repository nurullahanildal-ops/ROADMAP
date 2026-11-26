# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%52 bitti** (63 / 119) · bitiş ~2 gün

▶ **Şimdi:** [[Başlangıç hattı#^mot-bas-1n|MOT-BAS-1n Risk ve deneme: belirsiz teknik kararlar için küçük deneme (spike) maddesi; sonucu karar olur, sonra kod]] · Motor › Başlangıç hattı › 1 › 1n
**Sıradaki:** 2. [[Başlangıç hattı#^mot-bas-1o|MOT-BAS-1o]] · 3. [[Başlangıç hattı#^mot-bas-1p|MOT-BAS-1p]] · 4. [[Herkese açık sürüm#^yay-her-1b|YAY-HER-1b]]
**Bitiş:** en iyi ~1 gün · olası ~2 gün · kötü ~2 gün · güven orta (63 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %54"]
  P --> K1["Eklenti %71"]
  P --> K2["Pilot VAREZ %88"]
  P --> K3["Yayın %0"]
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
  - -- [[Başlangıç hattı#^mot-bas-1|1 Y8b Başlangıç hattı: fikirden soy ağacına, plan bitince kod (F-0001)]] · sıra 1
    - ~~[[Başlangıç hattı#^mot-bas-1a|1a Aşama durumu + kod kapısı: fikir → skill → benzer → indirme → ana dallar → kararlar → alt dallar / maddeler → dosya düzeni → kod; plan bitmeden kod maddesi başlamaz (test)]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1b|1b Ön skill kontrolü: kurulu skill taraması + `npx skills find`; aday listesi, kurma kişiye sorulur]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1c|1c Benzer yazılım: fikir merdiveni (§21) projenin ana fikrine; kapalı benzerde tersine mühendislik önerisi onaya]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1d|1d İndirme listesi: gereken dosya / paket / model sorulur, onayla indirilir, yeri `yh yer`]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1e|1e Ana dallar: şablona göre öneri (UI/UX-Brandkit, Backend, Altyapı ve dil, …; Claude projeye göre ekler), kişi onayı, alan notları]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1f|1f Kararlar önerilerle: dil, altyapı, tasarım dili (brandkit yoksa örnek üretmek için prompt) → `yh karar`]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1g|1g Alt dallar ve maddeler sırayla; `Harita.canvas` soy ağacı + Obsidian kasası açılır]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1h|1h Dosya düzeni çekirdeği: klasör iskeleti + CLAUDE.md taslağı (onaylı yazım, §12)]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1i|1i Yarım proje modu: keşif (§22) var olanı bulur, yalnız eksik dalları sorar (K-0006)]]~~ (iptal)
    - ~~[[Başlangıç hattı#^mot-bas-1j|1j Uçtan uca deneme: boş örnek projede hat baştan sona, kod kapısı testle]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1k|1k Amaç ve kapsam: tek cümle amaç, hedef kullanıcı, kapsam dışı (yapılmayacaklar), kilometre taşları + MVP; hattın ilk aşaması]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1l|1l Test stratejisi ve bitti tanımı: test / lint / doğrulama komutları, kanıt biçimi; kod başlamadan iskelet]]~~
    - ~~[[Başlangıç hattı#^mot-bas-1m|1m Hesaplar, maliyet, gizli bilgi, lisans: API anahtarı, barındırma, ücretli servis, .env düzeni, projenin lisansı (§8 kişiye)]]~~
    - ▶ **[[Başlangıç hattı#^mot-bas-1n|1n Risk ve deneme: belirsiz teknik kararlar için küçük deneme (spike) maddesi; sonucu karar olur, sonra kod]]** · sıra 1
    - ★ [[Başlangıç hattı#^mot-bas-1o|1o Plan kapanışı: bütün ağaç gözden geçirilir, yh dogrula + kapsam temiz, kişi onayı; kod kapısını açan madde]] · sıra 2
    - ★ [[Başlangıç hattı#^mot-bas-1p|1p Sonradan gelen ana dal: kod başladıktan sonra yeni dal eklenirse o dal için kısa hat (dal planı bitmeden o dalda kod yok)]] · sıra 3
  - -- [[Başlangıç hattı#^mot-bas-2|2 Yarım proje hattı: koddan çıkar, yalnız boşluğu sor, dal başına kod kapısı (K-0006)]] · sıra 13
    - ★ [[Başlangıç hattı#^mot-bas-2a|2a Önce bak, dokunma: keşif (§22.2) + son commit, açık dal, commit'lenmemiş iş, STATE/JOURNAL notları + anlık görüntü]] · sıra 13
    - ★ [[Başlangıç hattı#^mot-bas-2b|2b Amacı geri çıkar: README / commit / notlardan tek cümle, kişi doğrular; istenen ↔ yapılmış farkı (sapma listesi)]] · sıra 14
    - ★ [[Başlangıç hattı#^mot-bas-2c|2c Taban: build + test kişi onayıyla bir kez; kırmızılar ilk sorun kayıtları]] · sıra 15
    - ★ [[Başlangıç hattı#^mot-bas-2d|2d Var olanı ağaca dök: klasör / manifestten ana dallar, biten tek satır, açık yaprak; koddan okunan kararlar 'verilmiş karar' (sorulmaz)]] · sıra 16
    - ★ [[Başlangıç hattı#^mot-bas-2e|2e Boşluk analizi: başlangıç hattı aşamalarıyla karşılaştır, yalnız eksikleri sor; çelişen öneride varsayılan mevcut karar + değişim maliyeti]] · sıra 17
    - ★ [[Başlangıç hattı#^mot-bas-2f|2f Yarım iş ayıklama: açık dal / TODO / yarım madde için bitir · dondur · at önerisi, tek turda; eski bağımlılık ve borç sorun olur]] · sıra 18
    - ★ [[Başlangıç hattı#^mot-bas-2g|2g Yeni sıra: önce kırığı onar, sonra en çok iş açan yarımı bitir, en son yeni dallar]] · sıra 19
    - ~~[[Başlangıç hattı#^mot-bas-2h|2h Dal başına kod kapısı: planı tam dalda kod sürer, eksik dalda bekler]]~~
    - ★ [[Başlangıç hattı#^mot-bas-2i|2i Uçtan uca deneme: quest3_kask (YAY-HER-1 ikinci proje), ilk devir kaldığımız yerden]] · sıra 20
  - ~~[[Başlangıç hattı#^mot-bas-3|3 Fazlı plan promptunu ayırma: faz = kilometre taşı, işler dallara, faz kapısı, kayıpsız kapsam]]~~
  - ★ [[Başlangıç hattı#^mot-bas-4|4 hat kur: kapanış aşamasındaki kisi:: onay yh dogrula uyarısı verir (karar | el | §8 bekler)]] · sıra 21
  - ★ [[Başlangıç hattı#^mot-bas-5|5 indirme aşaması erken kapanır: ilk kayıt kaydedilince başka kayıt yoksa aşama biter, sonra ekle reddedilir (kararlar gibi toplu kapanış)]] · sıra 22
  - ★ [[Başlangıç hattı#^mot-bas-6|6 hat skill: tek ortak sözcük (text, notes) ilgisiz skill'leri 0.33 ile eşler; İngilizce dur sözcüğü ve en az 2 kök eşiği]] · sıra 23
  - ★ [[Başlangıç hattı#^mot-bas-7|7 hat alan notu yeni projede hemen 8 KB sınırını aşar (dogrula uyarısı); hat maddeleri ayrı nota ya da kısa alanlar]] · sıra 24
  - ★ [[Başlangıç hattı#^mot-bas-8|8 amac_sorgusu soru + cevabı birleştirir: benzer kartı Amaç ve tasarım istemi okunaksız; yalnız cevaplar, ilki amaç]] · sıra 25
  - ★ [[Başlangıç hattı#^mot-bas-9|9 bitti [ ] iken yalnız plan kapısını denetler: kisi:: (karar / el) maddesi onaysız kapanır; kapı türüne göre karar]] · sıra 26
- ~~[[Beyin ve devir|Beyin ve devir]]~~
- -- **[[Bilgi katmanı ve görünüm|Bilgi katmanı ve görünüm]]**
  - ~~[[Bilgi katmanı ve görünüm#^mot-gor-1|1 Y3 Bilgi katmanı + görünüm]]~~
  - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2|2 Soy ağacı grafiği: Obsidian'da grafik görünümü gibi yuvarlak, tıklanır, sürüklenir düğümler; yerleri soy ağacı gibi yukarıdan aşağı]] · sıra 27
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2a|2a Konum dosyası: motor her düğümün soy ağacındaki yerini, rengini ve bağlı notunu bir dosyaya yazar]] · sıra 27
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2b|2b Anlaşılır adlar: düğümde kod değil Türkçe ad yazar; ana dal › alt dal › madde, madde adı başlığın iki nokta öncesi]] · sıra 28
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2c|2c Grafik ekranı: eklenti dosyayı okuyup yuvarlak düğümleri ve üstten alta çizgileri çizer; yakınlaştırma, kaydırma, durum renkleri]] · sıra 29
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2d|2d Sürükleme ve tıklama: düğüm fareyle taşınır, çizgiler peşinden gelir; tıklayınca not açılır; üzerine gelince komşular vurgulanır; 'Düzenle' düğmesi ağaç yerleşimine döndürür]] · sıra 30
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2e|2e Kasaya kurulum: yh-kur eklentiyi projenin Obsidian kasasına koyar, var olan dosyaya dokunmaz; kurulum kişiye sorulur]] · sıra 31
    - ★ [[Bilgi katmanı ve görünüm#^mot-gor-2f|2f Deneme: kişi grafiği bu depoda ve VAREZ kasasında açıp dener]] · sıra —
- -- **[[Plan yürütücü|Plan yürütücü]]**
  - -- [[Plan yürütücü#^mot-kos-1|1 Plan yürütücü: alt ajan zinciri, kişi gerekene kadar (F-0003)]] · sıra 32
    - ~~[[Plan yürütücü#^mot-kos-1a|1a Deney: Agent `model` ve `effort` alt ajanda uygulanıyor mu, alt ajan iç içe ajan çağırıyor mu; sonuç `reference/kos.md` girişine yazılır (ölçüm)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1b|1b `yh kos sonraki`: iş paketi ≤ 2 KB ya da DUR + neden; kapılar `sira.kapi(otomatik=True)` (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1c|1c `yh kos kaydet <ID>`: sonucu doğrular, deneme sayar, ikinci başarısızlıkta durur + sorun açar, efor +1 (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1d|1d Alt ajan sözleşmesi `reference/kos.md`: giriş paket, çıkış ≤ 5 satır, commit / push / ağ yok, yazma kapsamı maddenin dosyaları]]~~
    - ~~[[Plan yürütücü#^mot-kos-1e|1e `/yh-kos` komutu + SKILL.md orkestratör döngüsü; bağlam ≥ %70 → devir kartı ve dur]]~~
    - ~~[[Plan yürütücü#^mot-kos-1f|1f Durma toplu sorusu: kişi gereken maddeler tek turda (`yh sor bekleyen_sorular`) ve devamda zincir kaldığı yerden sürer (test)]]~~
    - ~~[[Plan yürütücü#^mot-kos-1g|1g Kurulum: `kur_kullanici.py` genel, `yh-kur` proje bazlı `yh-kos` komutunu koyar; var olan dosyaya dokunmaz (test)]]~~
    - ★ [[Plan yürütücü#^mot-kos-1h|1h Ölçüm: aynı 5 madde elle kart ile ve zincirle; ana sohbet baytı / madde karşılaştırması, TASARIM'a yazılır (ölçüm)]] · sıra 32
    - ★ [[Plan yürütücü#^mot-kos-1i|1i Uçtan uca: boş örnek projede kurulumdan plan sonuna zincir, kişi gözetiminde (kişi: …)]] · sıra 33
  - ~~[[Plan yürütücü#^mot-kos-2|2 kos: baglam.json /clear sonrası eski oturumdan kalıyor; SessionStart sıfırlasın ya da kos oturum kimliğini denetlesin]]~~ (iptal)
  - ★ [[Plan yürütücü#^mot-kos-3|3 kos: başka oturumdan kalan baglam.json /clear sonrası ilk /yh-kos'u yanlış DUR'durur; tek tur içinde ölçüm güncellenmez (yalnız Stop kancası yazar)]] · sıra 34
  - ★ [[Plan yürütücü#^mot-kos-4|4 yh-isci alt ajan tipi: sözleşme sistem isteminde, Agent istemi yalnız paket (~600 bayt)]] · sıra —
  - ★ [[Plan yürütücü#^mot-kos-5|5 Orkestratör hafif modelde: /yh-kos komutu sonnet ile koşar, işi alt ajanlar yapar]] · sıra 35
  - ★ [[Plan yürütücü#^mot-kos-6|6 Alt ajan çıkışı tek satır; kanıt motorda (yh bitti), kaydet özeti kısalır]] · sıra 36
  - ★ [[Plan yürütücü#^mot-kos-7|7 Küçük maddeleri grupla: aynı alan + aynı model/efor + küçük boyut 2-3 madde tek alt ajana]] · sıra 37
  - ★ [[Plan yürütücü#^mot-kos-8|8 Kişi yokken onay: context-mode Agent istemini değiştiriyor, auto mod ilk çağrıyı onaylamıyor. Yerel eklenti yaması ([ctx:atla]) eklenti güncellemesinde kaybolur; yh saglik denetlesin]] · sıra 38
  - ★ [[Plan yürütücü#^mot-kos-9|9 Bağlam ölçümü abartılı: Stop kancası transcript JSONL baytını (meta + kanca yükü dahil) bağlam sayıyor; ince orkestratör %86 görünüp erken DUR alıyor]] · sıra 39
  - ~~[[Plan yürütücü#^mot-kos-10|10 Gece sürücüsü: betik her madde için yeni bir Claude oturumu açar, işi yaptırır, sonucu kaydeder ve sıradakine geçer; ayrı yönetici sohbet ve bağlam eşiği kalmaz]]~~
  - ~~[[Plan yürütücü#^mot-kos-11|11 Kişi yokken çalışma: soru sorulmaz; kişi ya da onay gereken madde beklemeye alınıp atlanır, zincir yapılabilecek başka maddeyle sürer; plan ilerleyebildiği kadar ilerler]]~~
  - ~~[[Plan yürütücü#^mot-kos-12|12 Kullanım limiti (5 saatlik ve haftalık): herhangi biri %99'a varınca yeni madde başlatılmaz; kaldığı yer yh'a yazılır, rapor verilir, o limit sıfırlanınca sürücü aynı noktadan sürer]]~~
  - ★ [[Plan yürütücü#^mot-kos-13|13 Gece dalı: kişi yokken yapılan iş ayrı bir dalda yürür, her madde ayrı commit olur, push yapılmaz; sabah kişi dalı inceleyip birleştirir]] · sıra —
  - ~~[[Plan yürütücü#^mot-kos-14|14 Yazma sınırı denetimi: alt ajan yalnız maddenin dosyalarına yazdı mı, motor sonucu kaydederken değişen dosyalara bakar]]~~
  - ★ [[Plan yürütücü#^mot-kos-15|15 Model seçimi otomatik: /yh maddeyi efor kademesindeki modelle alt ajana verir (opus gerekiyorsa opus); /yh-agir kalkar, devir kartındaki model satırı yalnız bilgi]] · sıra 40
  - ★ [[Plan yürütücü#^mot-kos-16|16 Model kararı Claude'da: madde eklenirken (yh ekle, hat maddeler, fikir yerlestir) Claude zorluğu değerlendirip efor:: yazar; anahtar sözcük tablosu yalnız yedek]] · sıra 41
  - ★ [[Plan yürütücü#^mot-kos-17|17 Bağlam dolunca devret: /yh-kos kendi kendine /clear yapamaz; bağlam eşiğinde ya da DUR bağlamda kalan zinciri arka planda yh kos sur'a (her madde yeni claude -p oturumu) devreder, kişi izni ayarda]] · sıra 42
- -- **[[Çekirdek|Çekirdek]]**
  - ~~[[Çekirdek#^mot-cek-1|1 Y1 Motor çekirdeği: ayrıştırıcı, ağ + döngü, sıralama, imleç, basla / bitti / iptal / ekle, sorun akışı, init + yazilim şablonu, kapılar, biçim sürümü, olay günlüğü, dogrula, SIMDI.md]]~~
  - ★ [[Çekirdek#^mot-cek-2|2 Ekleme denetimi: yh ekle yanlış değeri (ör. öncelik yuksek) yazmadan önce reddeder, doğru biçimi söyler]] · sıra 12
  - ★ [[Çekirdek#^mot-cek-3|3 Alan notlarını böl: Başlangıç hattı (12 KB) ve Plan yürütücü (10 KB) ≤ 8 KB; kimlikler ve bağlar korunur]] · sıra 43

### Eklenti

- -- **[[Eklenti ve kurulum|Eklenti ve kurulum]]**
  - -- [[Eklenti ve kurulum#^ekl-kur-1|1 Y4 Eklenti + /yh + yh-kur + keşif]] · sıra —
    - ~~[[Eklenti ve kurulum#^ekl-kur-1a|1a skills/yh/SKILL.md + reference/ (bicim, siralama, beyin, devir, dosya, fikir)]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1b|1b commands/yh.md (+ /yh-agir denemesi: model ön bilgisi)]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1c|1c Kancalar: SessionStart 3 satır imleç; Stop kapatılmamış iş + bağlam tahmini]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1d|1d `yh saglik` (§14) + `yh uyarla`]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1e|1e skills/yh-kur + `yh kur --kesif` (salt okuma, önbellek kullanıcı klasöründe)]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1f|1f Keşif katmanı: kod haritası (graphify / stdlib), sıcak noktalar, taban, `etki` niyeti]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-1g|1g .claude-plugin/plugin.json + kişinin kurulumu (`/plugin marketplace add`, `/plugin install`)]]~~
    - [[Eklenti ve kurulum#^ekl-kur-1h|1h İki gerçek oturum `/yh` ile madde kapattı]] · sıra —
    - ~~[[Eklenti ve kurulum#^ekl-kur-1i|1i /yh boş = devam, /yh <not> = önceki çıktıya ek, /yh-fikir <not> = soru turu + yerleştir]]~~
  - ~~[[Eklenti ve kurulum#^ekl-kur-2|2 Y8 Kademe 2–3 sürücüler (VS Code döngüsü, gece operatörü) + VAREZ DEV → fikir hattı]]~~ (iptal)
  - -- [[Eklenti ve kurulum#^ekl-kur-3|3 Çok proje / çok oturum: hangi kaldığımız yer (yer imi, seçim kuralı, ipucu, oturum başına [/], tam komut)]] · sıra 44
    - ~~[[Eklenti ve kurulum#^ekl-kur-3a|3a Yer imi: devir kartı ~/.yolharitasi/yerimleri.jsonl'e de yazılır (proje, madde, oturum, zaman, commit'lenmemiş sayısı); kaldigimiz_yer bütün projeleri görür]]~~
    - ~~[[Eklenti ve kurulum#^ekl-kur-3b|3b Seçim kuralı: commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan; tek öneri + 'Diğer:' satırı]]~~
    - ★ [[Eklenti ve kurulum#^ekl-kur-3c|3c İpucu: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı> seçimi doğrudan yapar]] · sıra 44
    - ★ [[Eklenti ve kurulum#^ekl-kur-3d|3d Oturum başına tek [/]: [/] maddeye oturum kimliği; farklı alanda paralel, aynı alan / dosyada çakışma reddi; yalnız sahibi kapanmış iş devralınır]] · sıra 45
    - ★ [[Eklenti ve kurulum#^ekl-kur-3e|3e Devir kartı 'Yaz' satırı tam komut: /yh <ID>, başka projede /yh <proje>:<ID>]] · sıra 46

### Pilot VAREZ

- -- **[[VAREZ pilotu|VAREZ pilotu]]**
  - ~~[[VAREZ pilotu#^pil-vz-1|1 Y5 VAREZ: ayar + init + içe aktarma]]~~
  - ~~[[VAREZ pilotu#^pil-vz-2|2 Y6 CLAUDE.md ↔ skill uyarlaması + açılışın yeniden ölçülmesi]]~~
  - [[VAREZ pilotu#^pil-vz-3|3 Y7 İki hafta kullanım + §17 ölçümleri, `anlik "onay"`]] · sıra —

### Yayın

- **[[Herkese açık sürüm|Herkese açık sürüm]]**
  - [[Herkese açık sürüm#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + quest3_kask "projeme kur" ile]] · sıra 4
    - ★ [[Herkese açık sürüm#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, Pilot VAREZ ve VAREZ'e ait her şey dışarıda]] · sıra 4
    - ★ [[Herkese açık sürüm#^yay-her-1c|1c VAREZ adaptörünü motordan çıkar: dosya.py VAREZ adaptörü ve saglik.py VAREZ_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]] · sıra 5
    - ★ [[Herkese açık sürüm#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde VAREZ, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]] · sıra 6
    - ★ [[Herkese açık sürüm#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]] · sıra 7
    - ★ [[Herkese açık sürüm#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]] · sıra 8
    - ★ [[Herkese açık sürüm#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]] · sıra 9
    - ★ [[Herkese açık sürüm#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]] · sıra 10
    - ★ [[Herkese açık sürüm#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]] · sıra 11
    - ★ [[Herkese açık sürüm#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —

<!-- /yh:roadmap -->
