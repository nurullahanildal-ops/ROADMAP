# Roadmap · yol-haritasi

Kod üretir; asıl kaynak alan notları. Kişinin notu bloğun dışına.

<!-- yh:roadmap -->
**%87 bitti** (568 / 652) · v0.1 %82 · bitiş ~1 gün

**Kilometre taşları:** v0.1 Özel yetenek reposu %82 · v1.0 Açık sürüm %75

▶ **Şimdi:** [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68a|MOT-KOS-68a Dosya tahmini ve geriye dönük ölçüm: metin, komut ve kardeş geçmişi sinyalleri, üretilen tahmin dosyası]] · Motor › Plan yürütücü (12. parça) › 68 › 68a
**Sıradaki:** 2. [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67b|MOT-KOS-67b]] · 3. [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-69a|MOT-KOS-69a]] · 4. [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70a|MOT-KOS-70a]]
**Bitiş:** en iyi ~1 gün · olası ~1 gün · kötü ~2 gün · güven orta (577 bitti kaydı, 14 gün)

```mermaid
flowchart TD
  P["yol-haritasi"]
  P --> K0["Motor %86"]
  P --> K1["Eklenti %100"]
  P --> K2["Yayın · son evre %81"]
  M0(["v0.1 Özel yetenek reposu"])
  M1(["v1.0 Açık sürüm"])
  M0 --> M1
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

- ~~[[Başlangıç hattı — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (1. parça)]]~~
- ~~[[Başlangıç hattı 2 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (2. parça)]]~~
- ~~[[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (3. parça)]]~~
- ~~[[Başlangıç hattı 4 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (4. parça)]]~~
- ~~[[Başlangıç hattı 5 — Fikirden soy ağacına kadar planı sırayla sorarak kurmak|Başlangıç hattı (5. parça)]]~~
- ~~[[Başlangıç hattı 6 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (6. parça)]]~~
- ~~[[Başlangıç hattı 7 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (7. parça)]]~~
- ~~[[Başlangıç hattı 8 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (8. parça)]]~~
- ~~[[Başlangıç hattı 9 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (9. parça)]]~~
- -- **[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (10. parça)]]**
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-62|62 Yeni projede hat kur alanı kendisi bulsun ya da açsın]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-63|63 Sorgu düzeltmesi: K-0020 ve K-0031 haritanın belli bir proje adı taşımadan örnek kalmasını istiyor]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-64|64 Sorgu düzeltmesi: K-0102 'yarım hattı tek komutla süren akış yok' bayat: yh yarim --hepsi var (MOT]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-65|65 Sorgu düzeltmesi: MOT-BAS-2i 'gerçek ikinci projede baştan sona dener' diyor, kanıt sahte STATE ku]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-66|66 Yarım hat: ad ortasında STATE / günlük / devam geçen defterler tanınmıyor]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-67|67 yh yarim --hepsi kurulmamış projede tek satır hatayla duruyor]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-68|68 Sorgu paketi yük taşıyan seçim olarak yh'nin kendi hat maddelerini veriyor, projenin kararlarını değil]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-69|69 Onay turu: durma satırı 13 konu, soru 12 konu diyor]]~~
  - ~~[[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-70|70 Ajan sorgu bulgusu motor bulgusuyla aynıysa onay turunda iki ayrı konu oluyor]]~~
  - ★ [[Başlangıç hattı 10 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71|71 Araç denetimi v2: proje analizine göre gerekli ve gereksiz araç]] · sıra 43
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71a|71a Sinyal tablosu `arac_sinyal.py` (kanca, MCP, LSP, alt ajan, skill; kategori ≤2; kurulu olan atlanır) ve test]] · sıra 43
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71b|71b Envanter: proje kancaları, skill'ler, ajanlar; kullanıcı düzeyi salt okunur öneri ve test]] · sıra 44
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71c|71c Projenin kendi oturum kayıtlarından araç başına kullanım sayımı (takvim sınırı yok, kayıt yoksa ölçülemedi) ve test]] · sıra 45
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71d|71d Karar kuralı: gerekli → koru; gerekli değil ve kullanılmıyor → kapat; belirsiz → koru (K-0194) ve test]] · sıra 46
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-71e|71e Çıktı biçimi (profil + kategori), tek onay turu, yarım ve yeni hatta bağlama, hat.md ve TASARIM güncel, uçtan uca test]] · sıra 47
- -- **[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (11. parça)]]**
  - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72|72 Yapay görünümlü arayüz denetimi]] · sıra 48
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72a|72a İz listesi verisi (görsel + metin) ve CC BY 4.0 atıf satırı]] · sıra 48
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72b|72b `yh hat kararlar iz`: dosya:satır tarayıcı ve ağır / hafif / temiz derecesi, test]] · sıra 49
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72c|72c Türkçe metin izleri sözlüğü, İngilizce ayrı, test]] · sıra 50
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-72d|72d Yön istemine ad değiştir testi ve yasak sözcükler; düzeltmenin tasarım skill'ine devri, yeni ve yarım hatta bağlama]] · sıra 51
  - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-73|73 Sorgu düzeltmesi: MOT-BAS-2i sade özeti yanıltıcı: yarım proje zincirinin 'gerçek bir projenin kop]] · sıra 52
  - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-74|74 Sorgu düzeltmesi: Aynı denetim bulgusu (MOT-BAS-2i kanıtı yapay) en az üç kez düzeltme maddesine ç]] · sıra 53
  - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75|75 Amaç aşamasında kısıtlar, var olan malzeme ve açık uçlu son soru]] · sıra 54
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75a|75a Kısıtlar ve var olan malzeme soruları, dört soru sınırı korunur]] · sıra 54
    - ★ [[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-75b|75b Tur sonu tek açık uçlu soru ve ölçülebilir kabul önerisi, test]] · sıra 55
  - ~~[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-76|76 Önlem: Alt ajan iç içe Agent çağrısı kanca yüzünden auto modda düşer]]~~
  - ~~[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-77|77 Önlem: Alt süreç çıktısı testte stdout None geliyor]]~~
  - ~~[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-78|78 Önlem: Açık stdin denemesi communicate ile yapılmaz]]~~
  - ~~[[Başlangıç hattı 11 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-79|79 Önlem: Başka projede kos: paket kökü ve önbellek yazımı]]~~
- -- **[[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (12. parça)]]**
  - ~~[[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-80|80 Önlem: context-mode Agent istemini değiştirir, auto mod alt ajan çağrısını onaylamaz]]~~
  - ~~[[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-81|81 Önlem: git-town bu makinede kurulamıyor (winget yok, exe Uygulama Denetimi'ne takılıyor)]]~~
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-82|82 Önlem: Harita koşuda eski kalıyor]] · sıra 12
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-83|83 Önlem: Harita tasarımı tarayıcıya göre yapıldı, hedef VS Code eklentisi]] · sıra 13
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-84|84 Önlem: Hat aşaması çocukları tek tek kapanınca aşama erken biter]] · sıra 14
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-85|85 Önlem: Heredoc ve çift tırnakta ters bölü yarılanır]] · sıra 15
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-86|86 Önlem: İkinci proje plan dosyası şişti ve çelişti]] · sıra 16
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-87|87 Önlem: Kanıtta boşluklu dosya yolu kesilir]] · sıra 17
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-88|88 Önlem: Kanıtta dosya yolu boşluk içeremez]] · sıra 18
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-89|89 Önlem: Kaynak düzenlemede Bash heredoc ters bölüyü yutar; yeni test adı var olan dosyayı ezebilir]] · sıra 19
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-90|90 Önlem: Kişinin görseli varken ajan varsayımı düzeni değiştirmez]] · sıra 20
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-91|91 Önlem: Kos bağlam eşiği tek turda hiç görülmüyordu]] · sıra 21
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-92|92 Önlem: Koşu commit'i yeni dosyayı atlayabiliyor; temiz klonda motor kırık kalır]] · sıra 22
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-93|93 Önlem: Mutasyon kopyası testleri depodaki motorla koşuyor]] · sıra 23
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-94|94 Önlem: mypy uvx ile Uygulama Denetimi'ne takılır]] · sıra 24
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-95|95 Önlem: Panelde tıklanan soru listeden düşmüyor, seçenekler birikiyor]] · sıra 25
  - ★ [[Başlangıç hattı 12 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-96|96 Önlem: Paylaşılan çalışma ağacında git stash ile önceki hâle bakmak başka işi siler]] · sıra 26
- -- **[[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak|Başlangıç hattı (13. parça)]]**
  - ~~[[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-97|97 Önlem: Plan metnine sızan özel ad bütün maddeleri kapatmaz]]~~
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-98|98 Önlem: Sohbette yh bitti ile kapanan madde canlı kaydı bırakıyordu]] · sıra 27
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-99|99 Önlem: Süzgeç fikir konusunu konu sayıyordu]] · sıra 28
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-100|100 Önlem: Testler gerçek tarayıcı açıyordu]] · sıra 29
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-101|101 Önlem: Testler yalnız yerel Python sürümünde koşunca alt sürüm kırılır]] · sıra 30
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-102|102 Önlem: Toplama yh'nin kendi dosyalarını kişinin commit'siz işi sanar]] · sıra 31
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-103|103 Önlem: Windows'ta git stdin'e metin kipiyle yol verilince git yolu yok sayar]] · sıra 32
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-104|104 Önlem: Write aracı CRLF yazabilir]] · sıra 33
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-105|105 Önlem: Önceden var olan test hatasında kanıta eşit olmayan N/M yazma]] · sıra 34
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-106|106 Önlem: Şablon TOML: dosya sonuna eklenen düz anahtar son tabloya düşer]] · sıra 35
  - ★ [[Başlangıç hattı 13 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-107|107 Önlem: Dış araç kurulumu önermeden önce imza ve Akıllı Uygulama Denetimi bakılır]] · sıra 36
- ~~[[Beyin ve devir — sorgulama beyni, devir kartı, dosya yeri ve fikir hattı|Beyin ve devir]]~~
- -- **[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni|Beyin ve devir (2. parça)]]**
  - ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-6|6 Hatadan derse otomatik: tekrar eden ret ders olur, paket dersi taşır (F-0013)]]~~
  - ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-7|7 Süzgeç yanlış CEVAP: ilgisiz karar eşleşmesi (komut haritası yeri sorusuna K-0020 döndü)]]~~
  - ~~[[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-8|8 Fikir merdiveni derlenmiş liste kaynaklarını kullansın]]~~
  - ★ [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9|9 Sıkıştırma sonrası kurtarma izi]] · sıra 56
    - ★ [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9a|9a Sıkıştırmadan sonraki ilk açılışta kurtarma olayı, test]] · sıra 56
    - ★ [[Beyin ve devir 2 — Sorgulama beyni, devir kartı ve dosya yeri düzeni#^mot-bey-9b|9b Devir kartında yeniden kuruldu satırı, test]] · sıra 57
- ~~[[Bilgi katmanı ve görünüm — projeyi baştan sona görmek|Bilgi katmanı ve görünüm]]~~
- ~~[[Bilgi katmanı ve görünüm 2 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (2. parça)]]~~
- ~~[[Bilgi katmanı ve görünüm 3 — Projeyi baştan sona tek yerden görmek|Bilgi katmanı ve görünüm (3. parça)]]~~
- ~~[[Harita — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita]]~~
- ~~[[Harita 2 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (2. parça)]]~~
- ~~[[Harita 3 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (3. parça)]]~~
- ~~[[Harita 4 — Projenin her ayrıntısını tek panelde görmek nerede kaldık|Harita (4. parça)]]~~
- ~~[[Harita 5 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (5. parça)]]~~
- ~~[[Harita 6 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (6. parça)]]~~
- ~~[[Harita 7 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (7. parça)]]~~
- ~~[[Harita 8 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (8. parça)]]~~
- ~~[[Harita 9 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (9. parça)]]~~
- ~~[[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (10. parça)]]~~
- -- **[[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol|Harita (11. parça)]]**
  - ~~[[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-43|43 Commit düğmesi ve koşu sonu satırları aynı gruplamayı kullanır; gizli denetim yalnız yeni satıra bakar, test]]~~
  - ★ [[Harita 11 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-44|44 Ekran testi: 1280x800'de metro ilk ekrana sığmıyor (kartlar 340 px)]] · sıra 40
- ~~[[Plan yürütücü — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (1. parça)]]~~
- ~~[[Plan yürütücü 2 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (2. parça)]]~~
- ~~[[Plan yürütücü 3 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (3. parça)]]~~
- ~~[[Plan yürütücü 4 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (4. parça)]]~~
- ~~[[Plan yürütücü 5 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (5. parça)]]~~
- ~~[[Plan yürütücü 6 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (6. parça)]]~~
- ~~[[Plan yürütücü 7 — Planı alt ajan zinciriyle, kişi gerekene kadar durmadan yürütmek|Plan yürütücü (7. parça)]]~~
- ~~[[Plan yürütücü 8 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (8. parça)]]~~
- ~~[[Plan yürütücü 9 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (9. parça)]]~~
- ~~[[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (10. parça)]]~~
- -- **[[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (11. parça)]]**
  - ~~[[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62|62 Kos başında sorunları ve dersleri kendiliğinden planla]]~~
  - -- [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63|63 İşçi çıkışına bulgu bayrağı]] · sıra 58
    - ~~[[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63a|63a İşçi satırına isteğe bağlı bayrak ve kısa not; kos olay günlüğüne yazar, test]]~~
    - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-63b|63b Bayraklı kapanış koşu durumu, devir ve yapılanlar raporunda görünür, test]] · sıra 58
  - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64|64 Skill yaşam döngüsü]] · sıra 59
    - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64a|64a Skill sağlığı ölçümü ve eşikte kişiye güncelleme sorusu, test]] · sıra 59
    - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64b|64b Tekrarlayan iş türünde skill üretme önerisi, test]] · sıra 60
    - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-64c|64c İşçi paketine skill: satırı: açıklaması uyan skill adı ya da 'yok · hat skill öner' (test)]] · sıra 61
  - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-65|65 Önlem: Alt ajan çağrısı context-mode kancası yüzünden auto modda reddediliyor]] · sıra 37
  - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-66|66 Önlem: Yeni .claude/agents tipi açık oturumda yüklenmez]] · sıra 38
  - -- [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67|67 Paralel koşunun güvenli temeli]] · sıra 2
    - ~~[[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67a|67a Kilit düzeltmesi: bitti iki aşamalı, doğrulama kilit dışında, pid ile bayatlık, 60 sn bekleme]]~~
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67b|67b Paralel çakışma kuralı: dosya bilgisi varsa aynı alan serbest, yoksa çakışır; ortak dosyalar; paralel hayır alanı]] · sıra 2
  - ★ [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68|68 Dosya tahmini]] · sıra 1
    - ▶ **[[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68a|68a Dosya tahmini ve geriye dönük ölçüm: metin, komut ve kardeş geçmişi sinyalleri, üretilen tahmin dosyası]]** · sıra 1
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68b|68b Öğrenme ve yeni maddede dosya listesi: biten işin gerçek dosyaları kayda geçer]] · sıra 39
- **[[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (12. parça)]]**
  - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-69|69 Kuru dalga ve erken kapı]] · sıra 3
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-69a|69a Kuru dalga ön izleme: birlikte koşabilecek N iş, elenenlerin nedeni, sıcak dosya raporu, erken kapı]] · sıra 3
  - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70|70 İş ağacı ve yuva]] · sıra 4
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70a|70a İş ağacı yaşam döngüsü: aç, işaretle, kapat, bayat temizlik]] · sıra 4
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70b|70b Yuvada ayar: kasa ana kökten, kod ve doğrulama iş ağacından; kancalar aynı çözümü kullanır]] · sıra 5
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70c|70c Test yalıtımı: sabit geçici adlar düzeltilir, üç kopyada aynı anda test temiz]] · sıra 9
  - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71|71 Birleştirme ve sürücü]] · sıra 6
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71a|71a Birleştirme: açık dala merge, çakışmada dal korunur ve iş sıraya döner, birleşim sonrası madde doğrulaması (test)]] · sıra 6
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71b|71b Sürücü yuva modeli: yuva başına oturum, canlı kayıtta yuva listesi, durum satırları]] · sıra 7
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71c|71c Eşzamanlı döngü: yuva başına ayrı oturum, biten yuva kaydedilir, birleştirilir, yeniden dolar]] · sıra 8
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71d|71d Limit, dur ve istek kancası çok yuvayla]] · sıra 10
  - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72|72 Belge, deneme ve hesap]] · sıra 11
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72a|72a Komut ve belge: koşu komutları paralel ayarı okur, işçi sözleşmesi ve tasarım güncellenir]] · sıra 11
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72b|72b Uçtan uca deneme ve gerçek ölçüm: sahte işçiyle üç iş, sonra seri ile paralel kıyas]] · sıra —
    - ★ [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72c|72c İki hesaba dağıtım: yuvalar hesaplar arasında, limiti dolan hesabın yuvası öbürüne geçer]] · sıra —
- **[[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma|Plan yürütücü (13. parça)]]**
  - ★ [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-73|73 Sorgu düzeltmesi: MOT-KOS-64c test edilemez kabul: 'uygun']] · sıra 41
  - ★ [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-74|74 Sorgu düzeltmesi: MOT-KOS-71a test edilemez kabul: 'hızlı']] · sıra 42
- -- **[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde|Sinir ağı]]**
  - ~~[[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1|1 Sinir ağı: bir iş bitince bütün notlar ve durum dosyaları senkron, notlar çift yönlü bağlı (F-0010)]]~~
  - ★ [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2|2 Kilometre kapısı: bitti tanımı sınanmadan kilometre bitmez]] · sıra 62
    - ★ [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2a|2a Sınama komutlu kilometre son maddede doğrulamaya geçer; kapı geç, koşullu ya da kal der, test]] · sıra 62
    - ★ [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2b|2b Komutsuz kilometre eskisi gibi kapanır, devirde sınanmadı uyarısı, test]] · sıra 63
    - ★ [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-2c|2c Koşullu sonuç kişiye tek soru; bayraklı kapanışta bütünsel sınama önerisi, test]] · sıra 64
- ~~[[Sorgu — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu]]~~
- -- **[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor|Sorgu (2. parça)]]**
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-4|4 Sorgu düzeltmesi: TASARIM kos'taki sorgu durmasını (MOT-SRG-1f) 'henüz yok' gösteriyor; kos.py uyg]]~~
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-5|5 Cevaplanmış sorgu bulgusu yeniden taramada yeniden sorulmasın]]~~
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-6|6 Motorun açtığı maddeye kaynak yok denmesin]]~~
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-7|7 Öneri cevabı madde kodu olmayan bulguda da madde açsın]]~~
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-8|8 Mimari denetimin tek girişi hat sırası olsun]]~~
  - ~~[[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-9|9 Bekçi öteki projenin adını depo dışındaki listeden arasın]]~~
  - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10|10 Bağlamsız gözden geçirme ve belge kod kayma raporu]] · sıra 65
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10a|10a `yh sorgula --taze`: yalnız kart + atıf dosyaları içeren istem paketi ve rubrik dosyaları, test]] · sıra 65
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10b|10b Alt ajan sonucu dosyaya, sohbete özet + yol; bulgu tekilleştirme ve sorgula biçimine birleştirme, test]] · sıra 66
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10c|10c `yh sorgula kayma`: MOT-VRM-5 taramasının dönemsel sunumu, fark başına "belge mi kod mu" sorusu]] · sıra 67
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-10d|10d Kanıt kuralı: çıktı dosyasının varlığı bitti sayılmaz, test]] · sıra 68
  - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11|11 Varsayım kaydı]] · sıra 69
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11a|11a Ekleme ve sonuç komutları, kanıtsız sonuç yok, test]] · sıra 69
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11b|11b Sorgula bağlantısı: mercek bulgusu kayda, çürüyen varsayım kararı sorgular, test]] · sıra 70
    - ★ [[Sorgu 2 — Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan yakala motor#^mot-srg-11c|11c Varsayımlar sorgu niyeti, kısa çıktı, test]] · sıra 71
- ~~[[Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı]]~~
- ~~[[Verim ve güvence 2 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (2. parça)]]~~
- ~~[[Verim ve güvence 3 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (3. parça)]]~~
- ~~[[Verim ve güvence 4 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (4. parça)]]~~
- **[[Verim ve güvence 5 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (5. parça)]]**
- **[[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test|Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı (6. parça)]]**
  - ★ [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20|20 Kişiyi bekleme süresi]] · sıra 72
    - ★ [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20a|20a Bekleyen sorulara yaş, cevap süresi ölçümü, test]] · sıra 72
    - ★ [[Verim ve güvence 6 — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-20b|20b Eski soru hatırlatması ve raporda bekleme süresi, test]] · sıra 73
- ~~[[Çekirdek — motorun çekirdeği|Çekirdek]]~~
- ~~[[Çekirdek 2 — motorun çekirdeği|Çekirdek (2. parça)]]~~
- **[[Çekirdek 3 — motorun çekirdeği|Çekirdek (3. parça)]]**
  - ★ [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16|16 Bölünme adayı puanı]] · sıra 74
    - ★ [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16a|16a Saf puan fonksiyonu, ayar eşiği ve atıf satırı, test]] · sıra 74
    - ★ [[Çekirdek 3 — motorun çekirdeği#^mot-cek-16b|16b Denetim ve sağlıkta eşik üstü alt maddesiz madde için plan önerisi, test]] · sıra 75

### ~~Eklenti~~

- ~~[[Eklenti ve kurulum — Claude Code eklentisi, yh, kancalar, projeme kur|Eklenti ve kurulum]]~~
- ~~[[Eklenti ve kurulum 2 — Claude Code eklentisi ve komutlar kolayca kurulur, güncel kalır|Eklenti ve kurulum (2. parça)]]~~

### Yayın (son evre)

- -- **[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm]]**
  - -- [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1|1 Y9 Herkese açık sürüm (README TR / EN, lisans) + ikinci projede "projeme kur" ile]] · sıra —
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1a|1a Ayrı GitHub reposu: claude-vscode kullanıcı düzeyi genel kurulum (proje bağımsız); önce özel, ikinci projede deneme, sonra açık (K-0007)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1b|1b Yayın paketi ayrı repo: yalnız otomasyonlar (motor, skills, commands, hooks, sablonlar, tests, README); yol-haritasi/ kasası, pilot dalı ve ikinci projeye ait her şey dışarıda]]~~ (iptal)
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1c|1c ikinci proje adaptörünü motordan çıkar: dosya.py ikinci proje adaptörü ve saglik.py PROJE_TASINACAK yerel bağlayıcıya (yayına girmez); motor genel kalır]]~~ (iptal)
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1d|1d Gizlilik denetimi: yayın paketinde proje adı, kişisel yol, e-posta, kullanıcı adı yok; denetim testi yayından önce çalışır]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1e|1e Çok platform başlatıcı: py -3.12 yerine py / python3 seçimi (hooks.json, kur_kullanici.py, SKILL.md); Linux ve macOS'ta çalışır]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1f|1f Lisans: LICENSE dosyası + plugin.json license (öneri MIT)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1g|1g README TR / EN: ne işe yarar, kısa yollar, kurulum; plugin.json repository / homepage / author, marketplace owner (taslak docs/YAYIN-METNI.md)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1h|1h CI: GitHub Actions unittest + ruff + mypy, Windows ve Ubuntu]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1i|1i Kaldırma ve güncelleme: kur_kullanici.py --kaldir; sürüm yükselince biçim göçü yolu]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1j|1j Dil: İngilizce motor çıktısı v1'de var mı yoksa kapsam dışı mı]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1k|1k CHANGELOG ve sürüm düzeni (0.1.0 → etiketler)]]~~
    - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1l|1l Kilometre taşları: v0.1 özel yetenek reposu (ikinci projede deneme), v1.0 açık sürüm; maddeler bağlanır, Bitiş tahmini taşlara göre]]~~
    - ★ [[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1m|1m Tarayıcıyla paylaşım: harita bitince Claude, Claude in Chrome ile GitHub'da yetenek reposunu açar; About, topics, README docs/YAYIN-METNI.md'den; şimdilik bekler (kişi izni 2026-11-26, başlarken son kez söylenir)]] · sıra —
    - ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-1n|1n Repo açılınca plugin.json repository / homepage / author, marketplace owner ve README <repo-url> doldurulur; görünen ad için gizlilik istisnası]]~~
  - ~~[[Herkese açık sürüm — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-9|9 Çözüm: test_kur 3 testi alt ajan kabuğunda stdout None ile kırılıyor (PowerShell'de 6/6)]]~~
- ~~[[Herkese açık sürüm 2 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (2. parça)]]~~
- ~~[[Herkese açık sürüm 3 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (3. parça)]]~~
- ~~[[Herkese açık sürüm 4 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (4. parça)]]~~
- **[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin|Herkese açık sürüm (5. parça)]]**
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12|12 Gerçek ikinci projede yarım hat baştan sona denenir]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12a|12a Kopyada onay turu 'hepsi' cevabıyla bitirilir, hat 20/20 tamamlanır, ilk devir kartı alınır]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-12b|12b Deneme kaydı: sorulan soru sayısı, takılan adımlar, bulunan hatalar madde olarak bağlanır]] · sıra —
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-13|13 Token tasarrufu ikinci projede gerçek sayımla ölçülür]] · sıra —
  - ~~[[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-14|14 Bekçi öteki projenin adını depo dışındaki listeden arasın]]~~ (iptal)
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-15|15 Sorgu düzeltmesi: Amacın yarısının dayandığı en riskli varsayım (gerçek projede çalışma) 'harita b]] · sıra —
  - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16|16 yh skill'lerini gerçek Claude ile sına]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16a|16a Tetik eval kümesi ve skill-creator ölçümü, rapor]] · sıra —
    - ★ [[Herkese açık sürüm 5 — başka biri yh'yi kurup kendi projesinde yol bulabilsin#^yay-her-16b|16b Uçtan uca durum sınaması betiği, elle çalışır]] · sıra —

<!-- /yh:roadmap -->
