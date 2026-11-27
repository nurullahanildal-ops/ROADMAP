# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%88 bitti** (204 / 231) · bitiş ~1 gün

▶ **Şimdi:** [[Harita#^mot-hrt-1a|MOT-HRT-1a Pano verisi: kaldığımız yer, son devir, commit'lenmemiş iş, sıradaki 5, kişiden beklenen kapı ve soru, bitiş tahmini; uret yeniler, okuma kipinde yazılmaz (test)]] · Motor › Harita › 1 › 1a
**Sıradaki:** 2. [[Harita#^mot-hrt-1b|MOT-HRT-1b]] · 3. [[Harita#^mot-hrt-1c|MOT-HRT-1c]] · 4. [[Harita#^mot-hrt-1d|MOT-HRT-1d]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~1 gün · güven orta (213 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %90"]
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
- ~~[[Başlangıç hattı 4|Başlangıç hattı (4. parça)]]~~
- ~~[[Beyin ve devir|Beyin ve devir]]~~
- ~~[[Bilgi katmanı ve görünüm|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3|Bilgi katmanı ve görünüm (3. parça)]]~~
- **[[Harita|Harita]]**
  - ★ [[Harita#^mot-hrt-1|1 Tek veri dosyası: pano, yol, sorunlar, dersler, kararlar, zaman çizelgesi tek dosyada (F-0012)]] · sıra 1
    - ▶ **[[Harita#^mot-hrt-1a|1a Pano verisi: kaldığımız yer, son devir, commit'lenmemiş iş, sıradaki 5, kişiden beklenen kapı ve soru, bitiş tahmini; uret yeniler, okuma kipinde yazılmaz (test)]]** · sıra 1
    - ★ [[Harita#^mot-hrt-1b|1b Sorunlar ve yolda çıkan hatalar: açık / kapanan sorunlar ve engelledikleri maddeler, dersler (belirti, sebep, çözüm), reddedilen kanıtlar; madde bağları (test)]] · sıra 2
    - ★ [[Harita#^mot-hrt-1c|1c Kararlar ve zaman çizelgesi: kararlar (soru, cevap, bağlı madde), olay günlüğünden günlere göre biten / açılan / reddedilen (test)]] · sıra 3
    - ★ [[Harita#^mot-hrt-1d|1d Yol ve madde ayrıntısı: sunum verisi kabul, kanıt, bağlı karar / ders / sorun ile genişler; 2000 maddelik örnekte veri ≤ 2 MB, üretim ≤ 2 sn (test)]] · sıra 4
  - ★ [[Harita#^mot-hrt-2|2 Harita sayfası: düz HTML + JS, kokpit + yol, ağsız (K-0072)]] · sıra 5
    - ★ [[Harita#^mot-hrt-2a|2a Kokpit: nerede kaldık, sırada, senden beklenen, sorunlar, yolda çıkan hatalar, bitiş kutuları; node sınaması (test)]] · sıra 5
    - ★ [[Harita#^mot-hrt-2b|2b Yol: dal şeritleri, ilerleme, Buradasın, biten dallar katlı; maddeye tıklayınca ayrıntı çekmecesi (test)]] · sıra 7
    - ★ [[Harita#^mot-hrt-2c|2c Arama ve süzgeç: durum, dal, kimlik; renk anahtarı; açık / koyu tema (test)]] · sıra 8
    - ★ [[Harita#^mot-hrt-2d|2d VS Code dışı yedek: aynı sayfa veri gömülü Harita.html; yh harita tarayıcıda açar, açılamazsa adres yazar (test)]] · sıra 6
  - ★ [[Harita#^mot-hrt-3|3 VS Code eklentisi: düz JS, derleme ve npm bağımlılığı yok (K-0071)]] · sıra 9
    - ★ [[Harita#^mot-hrt-3a|3a Panel ve canlı yenileme: 'yh: Haritayı aç' komutu; veri ve canlı koşu dosyası izlenir, çalışan madde vurgulu; sahte vscode ile node sınaması (test)]] · sıra 9
    - ★ [[Harita#^mot-hrt-3b|3b Tıkla aç: madde, sorun, ders, karar notu VS Code'da ilgili satırda açılır (test)]] · sıra 10
    - ★ [[Harita#^mot-hrt-3c|3c Durum çubuğu: yüzde ve şu anki madde; tıklayınca harita (test)]] · sıra 11
    - ★ [[Harita#^mot-hrt-3d|3d Paket ve kurulum: motor .vsix'i zipfile ile üretir; yh-kur kurulumu kişiye sorar (code --install-extension); kaldırma yolu (test)]] · sıra 12
  - ★ [[Harita#^mot-hrt-4|4 İlk kurulum yönlendirmesi (K-0073)]] · sıra 13
    - ★ [[Harita#^mot-hrt-4b|4b VS Code Başlarken adımları: kur, projeni anlat, haritayı aç, /yh ile sür (test: bildirim dosyası)]] · sıra 13
    - ★ [[Harita 2#^mot-hrt-4a|4a Karşılama: SessionStart kancası ilk oturumu fark eder; 3 satır tanıtım + tek sonraki adım (yeni / yarım proje) + harita açılır; kurulu olmayan projede bir kez /yh-kur önerisi (test)]] · sıra 14
    - ★ [[Harita 2#^mot-hrt-4c|4c Haritada Buradan başla kutusu: harita boşken ya da ilk günlerde komutlar ve ilk adım (test)]] · sıra 15
- **[[Harita 2|Harita (2. parça)]]**
  - ★ [[Harita 2#^mot-hrt-5|5 Geçiş ve deneme]] · sıra 16
    - ★ [[Harita 2#^mot-hrt-5a|5a Obsidian isteğe bağlı: yh-agac ve Harita.canvas varsayılan kurulumdan çıkar, yeni özellik almaz; TASARIM §11 yeniden; K-0067 yerine K-0071 (test: kurulum listesi)]] · sıra 17
    - ★ [[Harita 2#^mot-hrt-5b|5b Uçtan uca: boş örnek projede kurulum, karşılama, harita; madde bitince panel ve yedek yenilenir; dogrula temiz (test)]] · sıra 16
    - ★ [[Harita 2#^mot-hrt-5c|5c Görsel deneme: kişi haritadan nerede kaldığımızı, sıradaki işi, kendisinden bekleneni, sorunları ve hataları söyleyebiliyorsa onay]] · sıra 18
- ~~[[Plan yürütücü|Plan yürütücü (1. parça)]]~~
- ~~[[Plan yürütücü 2|Plan yürütücü (2. parça)]]~~
- ~~[[Plan yürütücü 3|Plan yürütücü (3. parça)]]~~
- ~~[[Plan yürütücü 4|Plan yürütücü (4. parça)]]~~
- ~~[[Plan yürütücü 5|Plan yürütücü (5. parça)]]~~
- ~~[[Sinir ağı|Sinir ağı]]~~
- ~~[[Sorgu|Sorgu]]~~
- ~~[[Çekirdek|Çekirdek]]~~

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum|Eklenti ve kurulum]]~~

### Yayın

- -- **[[Herkese açık sürüm|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + quest3_kask "projeme kur" ile]] · sıra 19
    - ★ [[Herkese açık sürüm#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]] · sıra —
    - ~~[[Herkese açık sürüm#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ★ [[Herkese açık sürüm#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]] · sıra 19
    - ★ [[Herkese açık sürüm#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]] · sıra 20
    - ~~[[Herkese açık sürüm#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]] · sıra 21
    - ★ [[Herkese açık sürüm#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]] · sıra 22
    - ★ [[Herkese açık sürüm#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]] · sıra 23
    - ~~[[Herkese açık sürüm#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ★ [[Herkese açık sürüm#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]] · sıra 24
    - ★ [[Herkese açık sürüm#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]] · sıra —
    - ★ [[Herkese açık sürüm#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
- ~~[[Herkese açık sürüm 2|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3|Herkese açık sürüm (3. parça)]]~~

<!-- /yh:roadmap -->
