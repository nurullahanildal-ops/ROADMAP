---
tur: fikir
id: F-0042
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-62, mot-kos-62a, mot-kos-62b, mot-kos-62c, mot-kos-62d
ilerleme: 5/5
uygulandi: 2026-12-01
---
# F-0042 Kos başında sorunları ve dersleri kendiliğinden planla

## Amaç

Her kos başında çözülebilir sorun ve önlemi eksik ders kendiliğinden maddeye dönsün, sonra sıralama çalışsın

## Kabul

- `yh kos hazirla` (`yh kos devret`in ilk işi): açık sorunlar kos teşhis sınıflarıyla sınıflanır: hata / bağımlılık / büyük → P0
  çözüm maddesi (çözüm maddesi zaten varsa yenisi açılmaz); karar → kişi soru turu; dış → tek satır "senden bekleyen", madde bekler,
  yeni teşhis / sorun açılmaz, aynı dış sorun ikinci kez açılmaz (K-0203) (test).
- Dersler (K-0204): dersin "Nasıl yakalanır" satırının testte / kodda karşılığı yoksa P1 önlem maddesi; aynı ders ikinci kez madde
  açmaz (test).
- Sonra `yh sira duzenle` (F-0041) çalışır; kos ilk maddeyi bu sıradan alır (test).
- Hazırlık çıktısı tek blok: planlanan sorunlar, açılan önlemler, bekleyen dış işler. kos.md ve `/yh-kos` komutu güncel.

## Boyut gerekçesi

M: sorun sınıflama (var olan teşhis sınıfları) + ders tarama + yineleme koruması + devret başına bağlama ve testler.

## İç tarama

- Açık sorunlar (2026-12-01): S-0042, S-0043, S-0044 üçü de dış (git-town kurulu değil); her koşu yeni teşhis sorunu açıp aynı dış
  engeli tekrar yazmış. Kişi kurulumu onayladı; winget'te paket yok, GitHub sürümü Uygulama Denetimi'ne takıldı (ders yazıldı).
- kos.md teşhis sınıfları: kapı, bağımlılık, büyük, dış, hata (`kos kaydet` TEŞHİS satırı); `istek.uygula` kuyruğu P0 maddeye çevirir.
- `yh ders` (ekle, doldur, bekleyen, tara): ders kaydı var; önlemin koda girip girmediği denetlenmiyor.
- `yh sor benzer "kos başında sorunları otomatik çöz"`: benzer kayıt yok.

## Dış tarama

Merdiven 1: kos teşhis sınıfları ve ders kayıtları yeniden kullanılır; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- İç: `yh sor benzer "kos başında sorunları otomatik çöz"`; `yh sor sorunlar`; kos.md teşhis sınıfları; `istek.uygula`

## Seçilen yol

Kendimiz: `kos hazirla` adımı var olan teşhis sınıflarını ve `istek.uygula` yolunu kullanır, sonunda `sira duzenle` çağırır.

## Neden hazırı değil

Sorun ve ders kayıtları yh'ye özgü; hazır yapı yok.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Kos başında sorunları ve dersleri kendiliğinden planla
  - 1a Sorun sınıflama ve çözüm maddesi (hata / bağımlılık / büyük → P0; var olan çözüm maddesi yinelenmez), test
  - 1b Dış sorun: tek satır hatırlatma, madde bekler, yeni teşhis ya da sorun açılmaz, test
  - 1c Ders önlem maddesi: yakalama satırının testte / kodda karşılığı yoksa P1, aynı ders bir kez, test
  - 1d `yh kos devret` başına bağlama, ardından `sira duzenle`; kos.md ve `/yh-kos` güncel, test

## Etki

Koşu her başladığında çözülebilir sorun kendiliğinden işe döner, dış engel her seferinde yeniden sorun açmaz, dersler önleme dönüşür.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62a|MOT-KOS-62a]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62b|MOT-KOS-62b]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62c|MOT-KOS-62c]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62d|MOT-KOS-62d]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-62|MOT-KOS-62]]
<!-- /yh:baglar -->
