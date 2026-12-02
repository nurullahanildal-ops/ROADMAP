---
tur: fikir
id: F-0053
durum: yerlesti
kaynak: kisi
tarih: 2026-12-02
boyut: M
oncelik: hemen
merdiven: 2
dogrulandi: evet
maddeler: mot-kos-75, mot-kos-75a, mot-kos-75b, mot-kos-75c, mot-kos-76, mot-kos-76a, mot-kos-76b, mot-kos-77, mot-kos-77a, mot-kos-77b, mot-kos-77c, mot-kos-78, mot-kos-78a, mot-kos-78b, mot-kos-78c
ilerleme: 15/15
uygulandi: 2026-12-02
---
# F-0053 Otomatik ajan sayısı: çakışmasız iş varsa 2-3 ajan, yoksa 1

## Amaç

Sürücü ajan sayısını kendisi seçer: her an çakışmasız hazır iş sayısına göre 1..tavan; bir ajan yavaş işteyken ötekiler başka işleri alır; kişi tavanı ayarlar, limit eşiğinde tavan iner

## Kabul

- `[kos] paralel = "oto"` (tavan 3) iken sahte işçiyle (`YH_CLAUDE`): 3 çakışmasız iş varsa 3 ajan, tek uygun iş varsa 1
  ajan çalışır; uzun iş sürerken çakışmasız yeni iş hazır olunca 2. yuva açılır.
- Dosya listesi olmayan madde öteki işleri bloklamaz (tahmin + ucuz ajan turu); yanlış tahmin 5a birleştirmeyle seri sıraya
  döner, kanıtsız `[x]` 0.
- `/yh-kos hiz 1|2|3|oto` tavanı değiştirir; koşu sürerken sonraki dolumda geçerli olur.
- Limit kullanımı eşiği geçince (varsayılan %80) tavan 1'e iner, limit sıfırlanınca geri çıkar.
- Durum satırı "N ajan · neden" der (çakışma / tavan / limit / iş yok).
- Gerçek ölçüm: aynı iş kümesinde seri ↔ oto duvar saati ve token (kişi başlatır).

## Boyut gerekçesi

M: altyapı F-0052 ile hazır (yuva, iş ağacı, birleştirme, eşzamanlı döngü, hesap dağıtımı). Yeni olan: genişliğin ayardan değil
o anki çakışmasız işten gelmesi, tavan komutu, limit duyarlılığı, seçimde tahmin, ucuz ajan turu, durum satırı. 8 yaprak, çoğu S.

## İç tarama

- `yuva.genislik` `[kos] paralel`'i sabit sayı okur; bu projede ayar yok, hep 1 ajan (K-0218 "şimdilik bırak").
- `esdongu.Surucu.calis` boş yuvaları doldurur; uygun iş yoksa yuva boş bekler: dolum zaten uyarlamalı, yalnız N elle.
- `sahiplik.cakisma(paralel=True)`: `dosyalar::` olmayan madde herkesle çakışır; yavaş bir dosyasız iş bütün yuvaları kilitler.
- Koşudaki seçim `_durum/dosya_tahmin.json`'u kullanmıyor; yalnız `paralel_plan` (kuru dalga) kullanıyor.
- Kuru dalga N=3: ortalama 1,38 (18 hazır iş, 13 dalga); 10 iş "dosya bilgisi yok", 5 iş dalga dolu.
- `_durum/dosya_gercek.json` (68b, 49 madde): rastgele üçlülerin %92'si gerçekte çakışmasız; en sıcak 4 dosya hariç %98.
  Darboğaz gerçek çakışma değil, dosya bilgisinin yokluğu.
- 68a ölçümü: motor tahmini kapsama medyan 0,0 (zayıf); K-0213 "isabet düşükse ucuz ajan turu" der.
- Limit `utilization` okunuyor (`kos.limit_doldu`, limit satırı): tavanı limite bağlamak için hazır veri.
- `paralel_plan.calistir` erken kapıda (< 1,5) kişiye soru açıyor: oto kipte gereksiz (düşük genişlik = 1 ajan).

## Dış tarama

Merdiven 2. basamakta durdu (kurulu platform `git worktree` + `claude -p` ve F-0052 parçaları); dış depo taraması gerekmedi.
Plan tarafının dış taraması F-0054'te.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- iç: `yh sor benzer` (otomatik ajan sayısı, hız ayarı, paralel oto tavan, limit yaklaşınca yavaşla): benzer yok
- iç: `yuva.py`, `esdongu.py`, `sahiplik.py`, `paralel_plan.py`, `dosya_tahmin.py`, `kos.py` limit okuma
- iç: kuru dalga ölçümü (`paralel_plan.hesapla`, N=3) ve `dosya_gercek.json` üçlü çakışma ölçümü
- karar: K-0213, K-0214, K-0218; bu fikrin cevapları K-0223, K-0224, K-0225

## Seçilen yol

F-0052 sürücüsü olduğu gibi kalır; genişlik kaynağı değişir: `[kos] paralel = "oto"` iken yuva sayısı tavan (varsayılan 3),
her dolumda yalnız çakışmasız hazır iş kadar yuva dolar (bugünkü döngü). Tavanı kişi `/yh-kos hiz` ile, limit eşiği motor
düşürür. Dosyasız iş seçimde tahminle değerlendirilir (K-0213); tahmin boşsa koşu başında ucuz model dosya listesi tahmini
çıkarır (json'a, notlara değil). Yanlış tahmin birleştirmede yakalanır, iş seri sıraya döner (5a). Varsayılan açık (K-0225).

## Neden hazırı değil

Paralel ajan yöneticileri (claude-squad, emdash, worktrunk) ajan sayısını kişiye bırakır; harita, çakışma kuralı ve kanıtı
bilmez. Gereken mantık motorun kendi seçicisinde; yazılan yalnız genişlik kaynağı ve tahmin bağlantısı.

## Lisans

Yeni bağımlılık yok; standart kitaplık.

## Yapı taslağı

alan: MOT-KOS

- 1 Otomatik genişlik
  - 1a Oto kip: paralel oto ve tavan, yuvalar çakışmasız hazır işe göre dolar, erken kapı oto kipte soru açmaz | sade: Koşu kaç ajan çalışacağına kendisi karar verir; uygun iş yoksa tek ajanla sürer.
  - 1b Hız komutu: yh-kos hiz 1, 2, 3 ya da oto; koşu sürerken sonraki dolumda geçerli | sade: Kişi en çok kaç ajan çalışacağını tek komutla değiştirir.
  - 1c Limit duyarlı tavan: kullanım eşiği geçince tavan 1, sıfırlanınca geri | sade: Kullanım sınırına yaklaşınca ajan sayısı kendiliğinden azalır.
- 2 Dosyasız işin bloklamaması
  - 2a Koşuda dosya tahmini: kesin liste yoksa seçim tahmini kullanır, tahminle başlayan iş çakışırsa seri döner | sade: Dosya listesi olmayan bir iş öteki ajanları durdurmaz.
  - 2b Ucuz ajan turu: koşu başında dosyasız hazır işlere ucuz modelle dosya listesi, tahmin dosyasına yazılır | sade: Eski işlerin hangi dosyalara dokunacağı koşudan önce ucuz bir ajanla çıkarılır.
- 3 Görünürlük ve deneme
  - 3a Durum satırı: kaç ajan çalışıyor ve neden | sade: Kişi o an kaç ajanın çalıştığını ve nedenini görür.
  - 3b Varsayılan açık: proje ve şablon oto, tavan 3; komut ve tasarım belgesi | sade: Otomatik ajan sayısı yeni projelerde baştan açık gelir.
  - 3c Uçtan uca: sahte işçiyle 3, 1, 2 genişlik senaryosu, sonra seri ile oto ölçümü | sade: Ajan sayısının işe göre gerçekten artıp azaldığı denenir ve hız kazancı ölçülür.

## Etki

- Değişen modüller: `yuva` (genişlik: oto + tavan + limit), `esdongu` (dolum, durum nedeni), `sahiplik` / seçim (tahmin),
  `dosya_tahmin` (ucuz ajan turu çıktısı), `paralel_plan` (oto kipte soru yok), `kos` (hiz komutu, durum satırı), `cli`.
- Belgeler: TASARIM §26; `skills/yh/reference/kos.md`; `commands/yh-kos.md`.
- Ayar: `[kos] paralel = "oto"`, `[kos] paralel_tavan = 3`, `[kos] limit_esik = 80`; şablon varsayılanı oto.
- Öteki projeler: eklentiyle gelir; varsayılan açık (K-0225), çakışmasız iş yoksa davranış bugünkü tek ajanla aynı.
- Bağlı fikir: F-0054 (plan anında dosya listesi) isabeti artırır; bu fikir ondan bağımsız çalışır.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-75a|MOT-KOS-75a]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-75b|MOT-KOS-75b]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-75c|MOT-KOS-75c]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-75|MOT-KOS-75]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-76a|MOT-KOS-76a]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-76b|MOT-KOS-76b]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-76|MOT-KOS-76]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-77a|MOT-KOS-77a]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-77b|MOT-KOS-77b]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-77c|MOT-KOS-77c]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-77|MOT-KOS-77]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-78a|MOT-KOS-78a]], [[Plan yürütücü 13 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-78|MOT-KOS-78]], [[Plan yürütücü 14 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-78b|MOT-KOS-78b]], [[Plan yürütücü 14 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-78c|MOT-KOS-78c]]
<!-- /yh:baglar -->

## Denetim (2026-12-02)

Sistem denetiminde başka projeye kurulum açısından bulunan mantık hataları ve çözümleri (kişi: "çöz"):

- İş ağacı yalnız git'teki dosyalardan açılır; git dışı bağımlılık (node_modules, .venv, .env) yoktur, başka projede ajanların
  testi kurulamaz. Çözüm MOT-KOS-78a (`[paralel] hazirla`, tutmazsa seri) ve 78b (`yh kos sina`: iki ağaçta aynı anda test;
  oto kip geçmeyen projede tavan 1, 75a kabulü). Varsayılan açık (77b) artık 78'e bağlı.
- Paralel kipte yazma sınırı sessizce kapalıydı (ana kök farkına bakıyordu, iş dalda commit'li). Çözüm 78c: dal farkıyla
  çakışma sınırı; başka yuvanın dosyası birleşmez, sahipsiz dosya genişleme kaydı (plan isabeti verisi).
- Limit eşiği yalnız 5 saatlik pencereye bakıyordu; asıl sınır haftalık: 75c kabulüne haftalık hız eklendi.
- Yarım projede içe aktarma listesiz madde üretir: 76b ucuz ajan turu içe aktarma sonrasında da çalışır.

