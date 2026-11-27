---
tur: fikir
id: F-0006
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: M
merdiven: 3
dogrulandi: evet
maddeler: mot-bas-10, mot-bas-10a, mot-bas-10b, mot-bas-10c, mot-bas-10d, mot-bas-10e
ilerleme: 6/6
uygulandi: 2026-11-27
---
# F-0006 Yarım projede mimari denetim: 3 soru

## Amaç

Yarım projeye girince analizden sonra 3 soru: amaca uygun mimari mi, backend doğru mu, dosya yapısı ve çekirdek doğru mu; düzeltmeler maddeye, büyük değişiklik kişiye

## Kabul

- Yarım proje hattı keşiften ve "var olanı ağaca dök"ten (MOT-BAS-2d) sonra 3 soruyu sırayla yürütür: (1) proje amacına göre mimari doğru mu, daha iyi yöntem var mı; (2) backend doğru kurulmuş mu; (3) dosya yapısı doğru mu, gerekirse çekirdek nasıl olmalı.
- Her soru için kısa cevap + kanıt (dosya / kod haritası / benzer proje) ve öneri yazılır; Claude seçenek menüsü değil gerekçeli öneri sunar.
- Düzeltme gerekiyorsa madde olur (bulundu:: denetim maddesi). Büyük mimari değişiklik (birden çok alana ya da çekirdek klasörlere dokunan) `kisi:: karar` kapısıyla tek turda kişiye sorulur; onaysız `[ ]` olarak sıraya girmez.
- Boşluk analizi (MOT-BAS-2e) denetimden sonra gelir (dependsOn).
- Uçtan uca testte örnek yarım projede 3 soru maddelere döner (test).

## Boyut gerekçesi

M: 5 alt madde, hepsi `hat.py` yarım proje akışı + `reference/hat.md` çevresinde; mevcut keşif (EKL-KUR-1e/1f), kod kapısı ve `kisi::` kapısı yeniden kullanılır. Yeni dış bağımlılık yok.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Yakın: MOT-BAS-2 yarım proje hattı (2a keşif, 2b amacı geri çıkar, 2d var olanı ağaca dök, 2e boşluk analizi). Mimari / backend / dosya yapısı sorgusu hiçbir adımda yok; 2e yalnız eksik aşamaları sorar, var olanın doğruluğunu değil.
- Kullanılacak: `yh kur --kesif` kod haritası ve sıcak noktalar (EKL-KUR-1f), dosya düzeni çekirdeği iskeleti (MOT-BAS-1h), fikir merdiveni benzer arama (§21.2), `kisi:: karar` kapısı.
- Kişi kararı K-0039: yarım proje hattına aşama; büyük değişiklik kişiye.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| import-linter/import-linter | 1274 | 2026-11-18 | BSD-2-Clause | Python | 2 | ilham | katman / bağımsızlık sözleşmeleri; denetimin "kural" biçimi için ilham, yalnız Python |
| sverweij/dependency-cruiser | 7472 | 2026-11-25 | MIT | JavaScript | 2 | ilham | bağımlılık kuralları + görselleştirme; yarım projede döngü / yasak yön bulgusu fikri |
| TNG/ArchUnit | 3908 | 2026-11-26 | Apache-2.0 | Java | 1 | ilham | mimari kuralları test olarak yazma; bulguları test maddesine çevirme fikri |
| arc42/arc42-template | 1339 | 2026-10-19 | NOASSERTION | Shell | 2 | ilham | mimari belgeleme başlıkları (bağlam, yapı taşları, kararlar); 3 sorunun kontrol listesi için |
| architecture-decision-record/architecture-decision-record | 17536 | 2026-11-21 | NOASSERTION | CSS | 1 | reddet | ADR örnekleri; yh `kararlar/` zaten aynı işi görüyor |

## Sorgular

- GitHub depo bilgisi: mimari kural denetleyiciler (Python / JS / Java) ve mimari belge şablonları; yalnız README / API, kod indirilmedi.

## Seçilen yol

Yeni yapı küçük: yarım proje hattına bir "mimari denetim" aşaması eklenir. Dil bağımsız kalır; araçları çalıştırmak yerine Claude keşif çıktısını (kod haritası, manifest, klasörler) ve proje amacını 3 soruyla değerlendirir, arc42 başlıklarından türetilmiş kısa kontrol listesi kullanılır. Bulgular mevcut `yh ekle --bulundu` ve `kisi:: karar` kapısıyla haritaya girer. Proje bir dilin denetleyicisini zaten kullanıyorsa (import-linter, dependency-cruiser, ArchUnit) çıktısı kanıt olarak okunur, kurulmaz.

## Neden hazırı değil

Bulunan araçlar tek dile bağlı ve kuralların önceden yazılmasını ister; yarım projede kural yoktur, önce amaca göre değerlendirme gerekir. yh standart kitaplıkla kalır (bağımlılık yok).

## Lisans

Kod alınmaz; yalnız ilham. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-BAS

- 1 Yarım projede mimari denetim: amaç ↔ mimari, backend, dosya yapısı; düzeltme maddeye, büyük değişiklik kişiye (F-0006)
  - 1a Amaç ↔ mimari: geri çıkarılan amaç (2b) + kod haritası (EKL-KUR-1f) ile mimari özet; daha iyi yöntem için benzer projeler (§21.2); gerekçeli öneri
  - 1b Backend denetimi: katmanlar, veri, API, hata ve test, gizli bilgi; her bulgu sorun ya da madde (bulundu::)
  - 1c Dosya yapısı: şablon çekirdeğiyle (MOT-BAS-1h) karşılaştır; gerekirse çekirdek önerisi (klasör iskeleti taslağı)
  - 1d Bulgular haritaya: küçük düzeltme doğrudan madde; büyük mimari değişiklik kisi:: karar kapısı + tek turda soru (ölçüt: dokunduğu alan / çekirdek klasör)
  - 1e Uçtan uca: örnek yarım projede 3 soru maddelere döner; boşluk analizi (2e) denetimden sonra (test_uctan_uca)

## Etki

- MOT-BAS-2 sırası değişir: 2d → mimari denetim → 2e.
- `skills/yh/reference/hat.md`, `docs/TASARIM.md` §22 yarım proje bölümü güncellenir.
- `yh-kur` yarım projede kurulum sonrası bu aşamayı önerir.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10a|MOT-BAS-10a]], [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10b|MOT-BAS-10b]], [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10c|MOT-BAS-10c]], [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10d|MOT-BAS-10d]], [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10e|MOT-BAS-10e]], [[Başlangıç hattı 3 — Fikirden soy ağacına kod yazılmadan önceki her adım sırayla sorularak#^mot-bas-10|MOT-BAS-10]]
<!-- /yh:baglar -->
