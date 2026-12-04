---
tur: fikir
id: F-0056
durum: yerlesti
kaynak: kisi
tarih: 2026-12-04
boyut: M
merdiven: 2
oncelik: hemen
dogrulandi: evet
maddeler: mot-kos-97, mot-kos-97a, mot-kos-97b, mot-kos-97c, mot-kos-98, mot-kos-98a, mot-kos-98b, mot-kos-98c, mot-kos-99, mot-kos-99a, mot-kos-99b
ilerleme: 11/11
uygulandi: 2026-12-04
---
# F-0056 Soru kutusu ve kanal bağlayıcısı: dış ajan soruları telefona taşır

## Amaç

Bütün projelerin ve ajanların kişiye soruları tek makine okur kutuda toplanır (öneri + 2 şık + serbest metin); yeni soru kanal komutuna gider, kişinin telefondan cevabı yh cevap ile evdeki bilgisayara döner.

## Kabul

- Süzgeçten SOR dönen her soru, kapı sorusu ve koşu durma sorusu kutuya tek JSON kaydı olarak düşer (proje, kök, ajan, madde, soru, öneri, iki şık, serbest metin izni, zaman, durum).
- `yh kutu --json` bütün projelerin bekleyen sorularını verir; bir dış ajan bunu okuyup sesle ya da telefonla sorabilir.
- `[kanal] motor = "komut"` varken yeni soru komuta stdin JSON olarak gider; sahte komutla testte soru ulaşır, hata olay günlüğüne yazılır.
- `yh cevap <kimlik> "<metin>" --kanal telefon` şık numarası ya da serbest metin alır; serbest metin "diğer" cevabı olur; başka projenin sorusu kendi köküne yazılır; kutuda durum kapanır.
- Bağlayıcı yoksa ve `[kos] ntfy_konu` doluysa soru ntfy ile gider (yedek, tek yön).

## Boyut gerekçesi

M: bir yeni modül (kutu + kanal), süzgece ve cevaba birer bağlantı, ntfy yedeği ve belge. Süzgeç, karar ve ntfy hazır.

## İç tarama

- `suzgec.suz` / `suzgec.cevap` (motor/yolharitasi/suzgec.py:178, :259): soru süzgeci ve cevap; kutuya yazma ve kutudan kapanma buraya bağlanır.
- `yh cevap` (motor/yolharitasi/cli.py:278): kişi cevabı, karar notu; `--kanal` eklenir.
- `kos.ntfy_gonder` (motor/yolharitasi/kos.py:2601): telefon bildirimi, yalnız gönderir; yedek kanal olur.
- Komut bağlayıcısı kalıbı `[dosya] motor = "komut"` (dosya.py): aynı kalıp `[kanal]` için kullanılır.
- `~/.yolharitasi/yerimleri.jsonl`: bütün projelerin kökü zaten burada; kutu proje kökünü buradan bulur.
- `yh sor benzer`: aynı iş yok.
- Kararlar: K-0255 (amaç genişler), K-0258 (yh kutusu + kanal bağlayıcısı; Telegram botu asistan projesinde; ntfy yedek).

## Dış tarama

Merdiven 2'de durdu (kurulu parçalar yapıyor); dış tarama kanal seçimi için yapıldı.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| binwiederhier/ntfy | 35891 | 2026-12-02 | Apache-2.0 | Go | 2 | kullan | liste kaynağı: serbest; yh'de kurulu, yedek kanal; serbest metin cevabı zayıf |
| python-telegram-bot/python-telegram-bot | 29638 | 2026-12-02 | GPL-3.0 | Python | 1 | reddet | liste kaynağı: serbest; paket kurulumu ister; asistan tarafı Bot API'yi doğrudan çağırır |
| humanlayer/humanlayer | 12996 | 2026-12-03 | Apache-2.0 | TypeScript | 1 | ilham | liste kaynağı: serbest; ajan aracı çağrısında insan onayı, kanal soyutlaması |
| danielmiessler/LifeOS | 20726 | 2026-11-18 | MIT | TypeScript | 1 | ilham | liste kaynağı: serbest; tek olay günlüğü + kesinti yönlendirmesi, adımın kişiye yazıp cevap beklemesi |

## Sorgular

- K-0254: böl (dört fikir).
- K-0255: amaç genişler, dış ajan yh'yi sürer.
- K-0256: yh deposunda yalnız dış ajanın yh'yi sürmesi için gerekenler.
- K-0258: kanal yeri.

## Seçilen yol

Kutu ve kanal yh'de genel kalır (standart kitaplık, JSON); iki yönlü Telegram botu asistan projesinde bağlayıcı komutu olarak yazılır. Bağlayıcısız projede ntfy yedeği.

## Neden hazırı değil

Kanal hazır (Telegram, ntfy), eksik olan yh'nin sorularını makine okur biçimde dışarı verip cevabı geri alan bağlantı. Paketli istemciler standart kitaplık kuralına uymaz.

## Lisans

Yeni bağımlılık yok (standart kitaplık). ntfy yalnız HTTP ile kullanılır.

## Yapı taslağı

alan: MOT-KOS

- 1 Soru kutusu
  - 1a Kutu biçimi ve kaydı: her kişi sorusu ortak kutuda tek JSON satırı (proje, kök, ajan, madde, soru, öneri, iki şık, serbest metin izni, zaman, durum), test | sade: Bütün projelerin kişiye soruları tek yerde, makinenin okuyacağı biçimde toplanır. | dosyalar: motor/yolharitasi/kutu.py, tests/test_kutu_1a.py
  - 1b `yh kutu [--json]` bekleyen soruları bütün projelerden listeler, komut girişi, test | sade: Bir ajan tek komutla bekleyen bütün soruları görür. | dosyalar: motor/yolharitasi/kutu.py, motor/yolharitasi/cli.py, tests/test_kutu_1b.py
  - 1c Süzgeç, kapı ve koşu durma soruları kutuya yazar, test | sade: yh'nin sorduğu her soru kendiliğinden kutuya düşer. | dosyalar: motor/yolharitasi/suzgec.py, tests/test_kutu_1c.py
- 2 Kanal bağlayıcısı | sonra: 1
  - 2a `[kanal] motor = "komut"`: yeni soruda komut stdin JSON ile çağrılır, hata olay günlüğüne, sahte komutla test | sade: Yeni soru kişinin seçtiği kanala (ör. telefon botu) kendiliğinden gider. | dosyalar: motor/yolharitasi/kanal.py, motor/yolharitasi/ayar.py, tests/test_kanal_2a.py
  - 2b Cevap yolu: `yh cevap <kimlik> "<metin>" --kanal telefon`, şık numarası ya da serbest metin ("diğer"), başka projenin sorusu kendi köküne, kutuda kapanış, test | sade: Kişinin telefondan verdiği cevap evdeki bilgisayarda doğru projeye yazılır. | dosyalar: motor/yolharitasi/suzgec.py, motor/yolharitasi/kutu.py, motor/yolharitasi/cli.py, tests/test_kanal_2b.py
  - 2c ntfy yedeği: bağlayıcı yoksa soru ntfy ile gider (öneri + şıklar metinde), test | sade: Bağlayıcı kurulmamış projede soru yine telefona bildirim olarak düşer. | dosyalar: motor/yolharitasi/kanal.py, motor/yolharitasi/kos.py, tests/test_kanal_2c.py
- 3 Belge ve amaç | sonra: 2
  - 3a Amaç cümlesi: bir dış ajan da yh'yi sürer, sorular telefona gider (README iki dil, proje tanıtımı, tasarım §0, ayar); CLAUDE.md satırı kişiye sorulur | sade: Belgeler yh'nin artık bir asistan tarafından da sürülebildiğini söyler. | dosyalar: README.md, README.en.md, docs/TASARIM.md, yol-haritasi/00 Proje Tanıtımı.md, .yolharitasi.toml
  - 3b Bağlayıcı sözleşmesi: JSON alanları, cevap komutu, örnek bağlayıcı | sade: Başka bir ajanı yh'ye bağlamak için gereken her şey tek sayfada. | dosyalar: skills/yh/reference/kanal.md, docs/TASARIM.md

## Etki

F-0057 (dış eylem onayı kutuya düşer) ve F-0058 (başsız sürücü soruları kutudan alır) buna dayanır. Kişi evde değilken de bütün ajanların sorularını telefondan cevaplar; koşu sabaha kadar beklemez.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-97a|MOT-KOS-97a]], [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-97b|MOT-KOS-97b]], [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-97c|MOT-KOS-97c]], [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-97|MOT-KOS-97]], [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-98|MOT-KOS-98]], [[Plan yürütücü 16 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-99|MOT-KOS-99]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-98a|MOT-KOS-98a]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-98b|MOT-KOS-98b]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-98c|MOT-KOS-98c]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-99a|MOT-KOS-99a]], [[Plan yürütücü 17 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-99b|MOT-KOS-99b]]
<!-- /yh:baglar -->
