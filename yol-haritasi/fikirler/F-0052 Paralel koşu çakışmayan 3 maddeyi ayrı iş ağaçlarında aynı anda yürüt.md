---
tur: fikir
id: F-0052
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: L
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-67, mot-kos-67a, mot-kos-67b, mot-kos-68, mot-kos-68a, mot-kos-68b, mot-kos-69, mot-kos-69a, mot-kos-70, mot-kos-70a, mot-kos-70b, mot-kos-70c, mot-kos-71, mot-kos-71a, mot-kos-71b, mot-kos-71c, mot-kos-71d, mot-kos-72, mot-kos-72a, mot-kos-72b, mot-kos-72c
ilerleme: 21/21
uygulandi: 2026-12-02
---
# F-0052 Paralel koşu: çakışmayan 3 maddeyi ayrı iş ağaçlarında aynı anda yürüt

## Amaç

Hazır ve birbirine dokunmayan en çok N (varsayılan 3) maddeyi ayrı git worktree'lerde aynı anda yürütmek; harita tek yerde kilitle; duvar saatinde hız, veri kaybı 0

## Kabul

- Sahte işçiyle (`YH_CLAUDE`) uçtan uca: 3 madde aynı anda, biri kasıtlı çakışmalı → 2'si açık dala birleşir, çakışan dalı
  korunarak seri sıraya döner; `yh dogrula` temiz, olay günlüğü tutarlı, kanıtsız `[x]` 0.
- Gerçek ölçüm: aynı 6 madde seri ↔ paralel duvar saati ve token (kişi başlatır).
- Dosya tahmini ölçüm komutu geçmişte (yalnız önceden bitenlerle) kapsama / yakalama / yanlış alarm verir.
- 3 iş ağacında aynı anda tam test koşusu temiz.

## Boyut gerekçesi

L: kilit, çakışma kuralı, dosya tahmini, iş ağacı, yuvada ayar, test yalıtımı, birleştirme, N yuvalı sürücü, belge ve deneme;
15 yaprak, çoğu S / M. Erken kapı (kuru dalga) sürücüden önce paralelliğin gerçekten tuttuğunu ölçer.

## İç tarama

- Çakışma kuralı var: `sahiplik.py` `cakisma` (aynı alan ya da ortak `dosyalar::`), `ikinci.py` `denetle` (MOT-KOS-41).
- Hazır 61 yaprağın 0'ında `dosyalar::` var; 39'u aynı alanda (MOT-BAS): bugün seçim dosyaya kör, alan kuralı paralelliği öldürür.
- `islem.bitti` doğrulama komutunu `olay.Kilit` içinde çalıştırıyor; kilit 10 sn bekler, 120 sn'den eski kilidi bayat sayıp
  siler: paralelde "harita kilitli" ya da iki yazıcı. Bugünkü `/yh-ikinci`'de de risk.
- Paylaşılan ağaçta 3 işçi: test öbürünün yarım dosyasını görür; `koruma.ihlal_izi` öbürünün commit'ini "HEAD oynadı" sayar;
  `kos.yazma_ihlali` taban → şimdi farkı öbürünün dosyalarını ihlal sayar; oto commit onları süpürür.
- `ayar.kok_bul` kasayı `cwd`'den çözer; `YH_KOK` başka projeyi gösterirse salt okuma: iş ağacındaki kanca eski kasa kopyasını okur.
- `kanit.komut_calistir` `cwd=kok`: doğrulama iş ağacında koşmalı.
- `koruma.onceki_test` geçici worktree kalıbı hazır (yeniden kullanılır).
- `kos sonraki --grupla N` eşleri tek ajana verir (paralel değil).
- Geriye dönük ölçüm (git log, 282 bitmiş madde, 3000 rastgele çift): gerçek ortak kod dosyası %16, `cli.py` / `TASARIM.md` /
  README / CHANGELOG hariç %8,7. Tahmin: yalnız metin kapsama medyan 0,33 (tahminsiz 51); metin + kardeş commit geçmişi
  0,71 (tahminsiz 13), çakışma yakalama 189/261, yanlış alarm 665/2739. Kardeş sinyali sonra bitenleri de saydı (iyimser).
- Sıcak dosyalar: `cli.py` 71, `kos.py` 67, `TASARIM.md` 50 madde.

## Dış tarama

Merdiven 2. basamakta durdu (kurulu platform: `git worktree` + `claude -p`); dış depo taraması gerekmedi.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Platform kararları: `git worktree` kullan; `claude -w/--worktree` reddet (sürücü dal / taban / temizliği yönetmeli, `-p` ile
davranışı doğrulanmadı); Agent `isolation: "worktree"` reddet (kasa kopyası ayrışır, zincir sürücüde).

## Sorgular

- iç: `yh sor benzer` (paralel ajan, alt ajan, ikinci ajan, çakışma, dal worktree, kilit, eşzamanlı)
- iç: TASARIM §5, §14, §18, §26; `reference/kos.md`
- iç: git log madde kodu → dosya geriye dönük ölçüm
- platform: `claude --help` worktree bayrağı

## Seçilen yol

Platform (`git worktree`) + motorun var olan parçaları (sahiplik, ikinci, kilit, onceki_test, önceki iz). İşçi başına iş
ağacı; harita ana kasada tek, kilitli; kasa commit'i yalnız sürücü; açık dala sürücü birleştirir (koşu ana dala ayrıca
birleştirmez, F-0026). Dosya listesi yalnız sıra seçimi için: tahmin `_durum/dosya_tahmin.json`'da (notlara yazılmaz),
kesin `dosyalar::` yazma sınırına girer. Kaçan çakışma: `merge --abort`, dal korunur, madde önceki izle seri sıraya döner.
Erken kapı: kuru dalga ortalaması 1,5'in altındaysa iş ağacı ve sürücü maddeleri bekler, kişiye sorulur.
Kararlar: K-0212 (P1), K-0213 (motor tahmini), K-0214 (önce tek hesap).

## Neden hazırı değil

Paralel ajan yöneticileri (tmux / arayüz temelli) harita, sahiplik, kanıt ve kasa kilidini bilmez; yalıtımı zaten git
worktree veriyor. Yazılan yalnız motorla platform arasındaki yapıştırıcı.

## Lisans

Yeni bağımlılık yok (git ve Claude Code kurulu); standart kitaplık.

## Yapı taslağı

alan: MOT-KOS

- 1 Paralel koşunun güvenli temeli
  - 1a Kilit düzeltmesi: bitti iki aşamalı, doğrulama kilit dışında, pid ile bayatlık, 60 sn bekleme | sade: İş kapanırken testler haritayı kilitli tutmaz; aynı anda çalışan iki ajan birbirinin kaydını bozamaz.
  - 1b Paralel çakışma kuralı: dosya bilgisi varsa aynı alan serbest, yoksa çakışır; ortak dosyalar; paralel hayır alanı | sade: Hangi işlerin birlikte yürüyebileceğine dosyalarına bakarak karar verilir.
- 2 Dosya tahmini
  - 2a Dosya tahmini ve geriye dönük ölçüm: metin, komut ve kardeş geçmişi sinyalleri, üretilen tahmin dosyası | sade: Her işin hangi dosyalara dokunacağı geçmişten tahmin edilir ve tahminin ne kadar tuttuğu ölçülür.
  - 2b Öğrenme ve yeni maddede dosya listesi: biten işin gerçek dosyaları kayda geçer | sade: Biten işin dokunduğu dosyalar kaydedilir, yeni yazılan işler dosya listesiyle gelir.
- 3 Kuru dalga ve erken kapı
  - 3a Kuru dalga ön izleme: birlikte koşabilecek N iş, elenenlerin nedeni, sıcak dosya raporu, erken kapı | sade: Hiçbir şey başlatmadan aynı anda kaç işin yürüyebileceği gösterilir; az çıkarsa devam etmeden sorulur.
- 4 İş ağacı ve yuva
  - 4a İş ağacı yaşam döngüsü: aç, işaretle, kapat, bayat temizlik | sade: Her ajan projenin ayrı bir kopyasında çalışır; iş bitince kopya temizlenir.
  - 4b Yuvada ayar: kasa ana kökten, kod ve doğrulama iş ağacından; kancalar aynı çözümü kullanır | sade: Ajan kendi kopyasında çalışsa da haritaya tek ortak yerden yazar.
  - 4c Test yalıtımı: sabit geçici adlar düzeltilir, üç kopyada aynı anda test temiz | sade: Üç ajanın testleri aynı anda çalışınca birbirini bozmaz.
- 5 Birleştirme ve sürücü
  - 5a Birleştirme: açık dala merge, çakışmada dal korunur ve iş sıraya döner, birleşim sonrası hızlı test | sade: Biten iş ana çalışmaya eklenir; çakışırsa iş kaybolmadan sıraya geri döner.
  - 5b Sürücü yuva modeli: yuva başına oturum, canlı kayıtta yuva listesi, durum satırları | sade: Koşu aynı anda birden çok işi ayrı ayrı izler.
  - 5c Eşzamanlı döngü: yuva başına ayrı oturum, biten yuva kaydedilir, birleştirilir, yeniden dolar | sade: Bir iş bitince yerine hemen çakışmayan yeni iş başlar.
  - 5d Limit, dur ve istek kancası çok yuvayla | sade: Kullanım sınırına gelince ya da kişi yazınca bütün ajanlar düzgünce durur.
- 6 Belge, deneme ve hesap
  - 6a Komut ve belge: koşu komutları paralel ayarı okur, işçi sözleşmesi ve tasarım güncellenir | sade: Paralel koşunun nasıl açılıp kullanılacağı belgelere yazılır.
  - 6b Uçtan uca deneme ve gerçek ölçüm: sahte işçiyle üç iş, sonra seri ile paralel kıyas | sade: Üç işin aynı anda sorunsuz yürüdüğü denenir ve ne kadar hız kazandırdığı ölçülür.
  - 6c İki hesaba dağıtım: yuvalar hesaplar arasında, limiti dolan hesabın yuvası öbürüne geçer | sade: Ajanlar iki hesaba bölünür; biri sınıra gelince öbürü devam eder.

## Etki

- Değişen modüller: `islem` (bitti), `olay` (Kilit), `sahiplik`, `ikinci`, `kos` (sürücü, kaydet, yazma sınırı, grup),
  `koruma` (ihlal izi), `kanit` (cwd), `ayar` (yuva işareti), kancalar (`hooks/yh_kanca.py`); yeni `isagaci.py`, dosya tahmini modülü.
- Belgeler: TASARIM §5, §14, §18, §26; `reference/kos.md`; `commands/yh-kos.md`; `.claude/agents/yh-isci.md` (korunan yol: kişi onayı).
- Ayar: `[kos] paralel` (varsayılan 1), `[paralel] ortak`; madde alanı `paralel:: hayir`.
- Öteki projeler: eklentiyle gelir; varsayılan kapalı, proje açar.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67a|MOT-KOS-67a]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67|MOT-KOS-67]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68|MOT-KOS-68]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-67b|MOT-KOS-67b]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68a|MOT-KOS-68a]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-68b|MOT-KOS-68b]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-69a|MOT-KOS-69a]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-69|MOT-KOS-69]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70a|MOT-KOS-70a]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70b|MOT-KOS-70b]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70c|MOT-KOS-70c]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-70|MOT-KOS-70]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71a|MOT-KOS-71a]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71b|MOT-KOS-71b]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71c|MOT-KOS-71c]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71d|MOT-KOS-71d]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-71|MOT-KOS-71]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72a|MOT-KOS-72a]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72b|MOT-KOS-72b]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72c|MOT-KOS-72c]], [[Plan yürütücü 12 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-72|MOT-KOS-72]]
<!-- /yh:baglar -->
