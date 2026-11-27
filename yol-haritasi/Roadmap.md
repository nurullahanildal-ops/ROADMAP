# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%90 bitti** (222 / 245) · bitiş ~1 gün

▶ **Şimdi:** [[Harita#^mot-hrt-4b|MOT-HRT-4b VS Code Başlarken adımları: kur, projeni anlat, haritayı aç, /yh ile sür (test: bildirim dosyası)]] · Motor › Harita › 4 › 4b
**Sıradaki:** 2. [[Harita 2#^mot-hrt-5b|MOT-HRT-5b]] · 3. [[Harita 2#^mot-hrt-5a|MOT-HRT-5a]] · 4. [[Harita 2#^mot-hrt-5c|MOT-HRT-5c]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~1 gün · güven orta (231 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %93"]
  P --> K1["Eklenti %100"]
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
- -- **[[Başlangıç hattı 4|Başlangıç hattı (4. parça)]]**
  - ~~[[Başlangıç hattı 4#^mot-bas-17|17 bitti [ ] iken korunan yol kapısı denetlenmez: dosyalar:: korunan yoldaki madde onaysız kapanır]]~~
  - ~~[[Başlangıç hattı 4#^mot-bas-18|18 test_commit_kaniti_git_ile_dogrulanir kararsız: tam takımda bir kez 'kanıt tanınmadı' (commit SHA doğrulanmadı), tek başına geçer]]~~
  - ~~[[Başlangıç hattı 4#^mot-bas-19|19 Kanıt biçimi: hat.md önerdiği 'skill: kurulu <ad>, aday yok' kanıtı yh bitti'de tanınmıyor]]~~
  - ~~[[Başlangıç hattı 4#^mot-bas-20|20 benzer aşaması [arastirma] ag = kapali iken kapanamıyor: L boyut 5 depo + GitHub doğrulaması ister; iç taramayla kapanış yolu]]~~
  - ~~[[Başlangıç hattı 4#^mot-bas-21|21 maddeler aşaması kilometre taşına bağlamıyor: yh ekle --kilometre yok, plan sonunda M1/M2 0/0 görünüyor]]~~
  - ★ [[Başlangıç hattı 4#^mot-bas-22|22 Çekirdek ölçüt: yarım projede ilk oturum doğru sıradaki işi buluyor mu, kaç token harcıyor (test)]] · sıra 11
- ~~[[Beyin ve devir|Beyin ve devir]]~~
- **[[Beyin ve devir 2|Beyin ve devir (2. parça)]]**
  - ★ [[Beyin ve devir 2#^mot-bey-6|6 Hatadan derse otomatik: tekrar eden ret ders olur, paket dersi taşır (F-0013)]] · sıra 12
    - ★ [[Beyin ve devir 2#^mot-bey-6a|6a Kalıp ve sayaç: ret ve sorun nedenleri kalıba indirgenir (sayı, kimlik, yol atılır); 3. tekrarda taslak ders ve olay (test)]] · sıra 12
    - ★ [[Beyin ve devir 2#^mot-bey-6b|6b Taslak dersin dolması: yh ve kos turunda taslak ders varsa önce doldurulur; dolmayan taslak işaretli kalır (test)]] · sıra 13
    - ★ [[Beyin ve devir 2#^mot-bey-6c|6c Süreç dersi pakete: dosyaya bağlı olmayan dersler her kos paketinde en çok 2 satır (test)]] · sıra 14
    - ★ [[Beyin ve devir 2#^mot-bey-6d|6d Sorun kapanışında ders: dersiz kapanışta uyarı; aynı tür 2. kez kapanıyorsa ders önerisi; engellemez (test)]] · sıra 15
    - ★ [[Beyin ve devir 2#^mot-bey-6e|6e Harita verisi ve geçmiş: tekrar eden kalıplar harita verisine girer; günlükteki 36 ret bir kez taranır, kuru koşu kişiye (test)]] · sıra 16
- ~~[[Bilgi katmanı ve görünüm|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3|Bilgi katmanı ve görünüm (3. parça)]]~~
- -- **[[Harita|Harita]]**
  - ~~[[Harita#^mot-hrt-1|1 Tek veri dosyası: pano, yol, sorunlar, dersler, kararlar, zaman çizelgesi tek dosyada (F-0012)]]~~
  - ~~[[Harita#^mot-hrt-2|2 Harita sayfası: düz HTML + JS, kokpit + yol, ağsız (K-0072)]]~~
  - ~~[[Harita#^mot-hrt-3|3 VS Code eklentisi: düz JS, derleme ve npm bağımlılığı yok (K-0071)]]~~
  - -- [[Harita#^mot-hrt-4|4 İlk kurulum yönlendirmesi (K-0073)]] · sıra 1
    - ▶ **[[Harita#^mot-hrt-4b|4b VS Code Başlarken adımları: kur, projeni anlat, haritayı aç, /yh ile sür (test: bildirim dosyası)]]** · sıra 1
    - ~~[[Harita 2#^mot-hrt-4a|4a Karşılama: SessionStart kancası ilk oturumu fark eder; 3 satır tanıtım + tek sonraki adım (yeni / yarım proje) + harita açılır; kurulu olmayan projede bir kez /yh-kur önerisi (test)]]~~
    - ~~[[Harita 2#^mot-hrt-4c|4c Haritada Buradan başla kutusu: harita boşken ya da ilk günlerde komutlar ve ilk adım (test)]]~~
- **[[Harita 2|Harita (2. parça)]]**
  - ★ [[Harita 2#^mot-hrt-5|5 Geçiş ve deneme]] · sıra 2
    - ★ [[Harita 2#^mot-hrt-5a|5a Obsidian isteğe bağlı: yh-agac ve Harita.canvas varsayılan kurulumdan çıkar, yeni özellik almaz; TASARIM §11 yeniden; K-0067 yerine K-0071 (test: kurulum listesi)]] · sıra 3
    - ★ [[Harita 2#^mot-hrt-5b|5b Uçtan uca: boş örnek projede kurulum, karşılama, harita; madde bitince panel ve yedek yenilenir; dogrula temiz (test)]] · sıra 2
    - ★ [[Harita 2#^mot-hrt-5c|5c Görsel deneme: kişi haritadan nerede kaldığımızı, sıradaki işi, kendisinden bekleneni, sorunları ve hataları söyleyebiliyorsa onay]] · sıra 4
- ~~[[Plan yürütücü|Plan yürütücü (1. parça)]]~~
- ~~[[Plan yürütücü 2|Plan yürütücü (2. parça)]]~~
- ~~[[Plan yürütücü 3|Plan yürütücü (3. parça)]]~~
- ~~[[Plan yürütücü 4|Plan yürütücü (4. parça)]]~~
- -- **[[Plan yürütücü 5|Plan yürütücü (5. parça)]]**
  - ~~[[Plan yürütücü 5#^mot-kos-26|26 kos kaydet yazma sınırı motorun kendi önbelleğini (.yolharitasi/onbellek/*.json) alt ajan yazması sayıyor; kapanmış maddeye TEKRAR (opus) veriyor]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-27|27 kos durum zincirde bağlamı ve madde ölçümünü okuyamıyor ('bağlam bilinmiyor', 'ölçülemedi'): %70 eşiği fiilen çalışmıyor]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-28|28 context-mode kancası alt ajan istemini değiştiriyor: blok isteme önceden konunca ilk çağrı geçiyor ama ana sohbete madde başına ~4 KB ekleniyor; reference/kos.md'ye yaz ya da kancayı alt ajanda kapat]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-29|29 kos sonraki --grupla N CLI bayrağı (cli.py) + kos.md ve yh-kos.md GRUP akış metni]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-30|30 Tek zincir kilidi: sürücü ya da başka hesap zinciri sürerken kos sonraki DUR verir (iki hesap aynı işi yapmasın)]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-31|31 Aynı hesapta ikinci sohbet kilidi (oturum kimliği) + yazma kancası: zincir başka yerde sürerken Edit/Write reddedilir]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-8|8 Kişi yokken onay: context-mode Agent istemini değiştiriyor, auto mod ilk çağrıyı onaylamıyor. Yerel eklenti yaması ([ctx:atla]) eklenti güncellemesinde kaybolur; yh saglik denetlesin]]~~
  - ~~[[Plan yürütücü 5#^mot-kos-9|9 Bağlam ölçümü abartılı: Stop kancası transcript JSONL baytını (meta + kanca yükü dahil) bağlam sayıyor; ince orkestratör %86 görünüp erken DUR alıyor]]~~
  - ★ [[Plan yürütücü 5#^mot-kos-32|32 Sürücü yazma kuyruğu: sohbet beklemez, commit yalnız maddenin dosyaları (F-0014)]] · sıra 17
    - ★ [[Plan yürütücü 5#^mot-kos-32a|32a İşçi yazı kaydı ve commit sınırı: sürücü ortamında yazma kancası işçinin yollarını kaydeder; madde commit'i yalnız bunları alır; kayıt yoksa fark yöntemi (test)]] · sıra 17
    - ★ [[Plan yürütücü 5#^mot-kos-32b|32b Yazma kuyruğu: sürücü canlıyken yh yazıları kuyruğa girer; madde arasında ve bitişte sırayla uygulanır; olay yazılır (test)]] · sıra 18
    - ★ [[Plan yürütücü 5#^mot-kos-32c|32c Sohbet kancası: fikir ve karar yolları engellenmez, kuyruğa alınır ve kişiye söylenir; kod dosyasında engel sürer (test)]] · sıra 19
    - ★ [[Plan yürütücü 5#^mot-kos-32d|32d Harita ve çakışma: pano sürücünün yerini ve kuyruk sayısını gösterir; uygulanamayan yazı sorun olur (test)]] · sıra 20
- ~~[[Sinir ağı|Sinir ağı]]~~
- ~~[[Sorgu|Sorgu]]~~
- ~~[[Çekirdek|Çekirdek]]~~

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum|Eklenti ve kurulum]]~~

### Yayın

- -- **[[Herkese açık sürüm|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + ikinci projede "projeme kur" ile]] · sıra 5
    - ★ [[Herkese açık sürüm#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]] · sıra —
    - ~~[[Herkese açık sürüm#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ★ [[Herkese açık sürüm#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]] · sıra 5
    - ★ [[Herkese açık sürüm#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]] · sıra 6
    - ~~[[Herkese açık sürüm#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]] · sıra 7
    - ★ [[Herkese açık sürüm#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]] · sıra 8
    - ★ [[Herkese açık sürüm#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]] · sıra 9
    - ~~[[Herkese açık sürüm#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]] · sıra 10
    - ★ [[Herkese açık sürüm#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
- ~~[[Herkese açık sürüm 2|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3|Herkese açık sürüm (3. parça)]]~~

<!-- /yh:roadmap -->
