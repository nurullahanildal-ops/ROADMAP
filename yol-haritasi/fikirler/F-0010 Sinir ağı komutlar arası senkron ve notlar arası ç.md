---
tur: fikir
id: F-0010
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
dogrulandi: evet
maddeler: mot-ag-1, mot-ag-1a, mot-ag-1b, mot-ag-1c, mot-ag-1d, mot-ag-1e, mot-ag-1f, mot-ag-1g
---
# F-0010 Sinir ağı: komutlar arası senkron ve notlar arası çift yönlü bağ

## Amaç

Bir iş bittiğinde ilgili bütün md notları ve durum dosyaları kendiliğinden güncellensin; madde, sorun, karar, ders, fikir notları Obsidian grafiğinde çift yönlü bağla birbirine bağlansın

## Kabul

- Tek yayılım noktası: her durum değiştiren komut (kos, hat, kilometre, karar, plan dahil) sonunda olay günlüğünün son imlecinden bu yana yazılan olayları okur ve bağ tablosundaki tüketicileri çalıştırır (görünüm, yer imi, kos durumu, devir, geri bağlar); `cli.DEGISTIREN` ve dağınık `yerimi.guncelle` çağrıları bu tabloya taşınır; tüketici hatası komutu düşürmez, uyarı olur (test).
- Bağ alanları wikilink: `sorun::`, `karar::`, `bulundu::`, `kaynak::` yeni yazımda `[[S-0020 …|S-0020]]` biçiminde; ayrıştırıcı düz ve wikilink biçimini aynı okur; `yh yeniden bagla --uygula` eski alanları dönüştürür, kimlik sayısı değişmez (test).
- Geri bağ: sorun, karar, ders ve fikir notlarında kodun sahip olduğu `<!-- yh:baglar -->` bloğu madde, karar, sorun, ders bağlarını iki yönlü taşır; blok dışı gövdeye dokunulmaz; bağ yoksa blok yazılmaz (test).
- Kapanış zinciri: `bitti` → bağlı sorun kapanır, üst madde, fikir kartı ilerlemesi (`maddeler:` hepsi bitince `durum: tamam`), kilometre ilerlemesi, karar notunda `uygulandi:` işareti, `bulundu::` kaynağına not; aynı soru iki maddede açıksa tek cevap ikisini de kapatır (test).
- Bayat durum yok: `kos durum` son çıkışı, bağlı sorun kapandıysa ya da madde bittiyse "(çözüldü)" yazar; devir ve SIMDI aynı kuralı izler (test).
- Denetim: `yh dogrula` kopuk bağ (hedefi yok), tek yönlü bağ (geri bağ eksik) ve yetim not (hiç bağı yok) bildirir; `yh ag durum` düğüm, bağ, yetim sayısını ≤ 1 KB verir (test).
- Uçtan uca: örnek kasada ekle → sorun → cevap → bitti zinciri sonrası bütün türetilmiş dosyalar güncel, dogrula temiz (test_uctan_uca); bu kasada `yh yeniden bagla` kuru koşusu kişiye raporlanır.

## Boyut gerekçesi

L: 7 alt madde; yeni modül `motor/yolharitasi/ag.py` (bağ tablosu + yayılım + geri bağ bloğu) ve `cli.py`, `islem.py`, `harita.py` (ayrıştırıcı), `kos.py`, `dogrula.py`, `bilgi.py`, `fikir.py`, `yeniden.py` dokunuşu; TASARIM §23.2'ye bağ tablosu, yeni §28. Yeni bağımlılık yok.

## İç tarama

- Var olan: olay günlüğü (`olay.yaz`, 50+ olay türü, her yazma komutu ekliyor); `cli.DEGISTIREN` kümesi 17 komutta `gorunum.uret` çalıştırıyor; `yerimi.guncelle` yalnız basla / bitti / iptal sonrası; `islem.bitti` üst maddeyi ve bağlı sorunu kapatıyor (`kapanan_sorun`).
- Boşluklar (2026-11-27 ölçüldü): `kos`, `hat`, `kilometre`, `karar`, `plan`, `faz`, `yer` DEGISTIREN'de yok, görünüm eski kalıyor; `kos durum` son çıkışı S-0020 kapandıktan ve MOT-CEK-2 bittikten sonra hâlâ "DUR MOT-CEK-2" gösteriyor; madde alanları `sorun:: S-0020`, `karar:: K-0055`, `bulundu:: mot-cek-2` düz metin, Obsidian grafiğinde bağ değil; 56 karar notunun 56'sında wikilink yok, 14 ders notundan 1'inde var; MOT-CEK-3 ve MOT-CEK-8 aynı soruyu taşıdı, cevap elle iki kez verildi.
- `yh sor benzer`: benzer kayıt yok. TASARIM §23.2 "kim kimi besler" tablosu belge olarak var, kodda karşılığı yok.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|
| blacksmithgu/obsidian-dataview | 9459 | 2025-11-17 | MIT | TypeScript | 3 | ilham | satır içi alan `anahtar:: [[not]]` hem sorgulanır hem Obsidian bağı sayılır; bizim `alan::` biçimi zaten bu, değer wikilink olunca grafik kendiliğinden bağlanır |
| michaelpporter/breadcrumbs | 853 | 2026-11-25 | MIT | TypeScript | 3 | ilham | türlü bağ (up / down / next) ve çıkarılan ters bağ: tek yön yazılır, karşı yön türetilir; geri bağ bloğu bu ilkeyle |
| foambubble/foam | 17504 | 2026-11-26 | NOASSERTION | TypeScript | 2 | ilham | geri bağ ve kopuk bağ denetimi, kodun sahip olduğu işaretli blok; gövdeye dokunmadan bağ bakımı |
| srid/neuron | 1562 | 2026-09-28 | AGPL-3.0 | Haskell | 1 | ilham | üst bağ / geri bağ, yetim not; yalnız fikir (AGPL, kod alınmaz) |
| pydoit/doit | 2101 | 2026-11-21 | MIT | Python | 2 | ilham | görev → dosya bağımlılığı, yalnız etkilenen türetilmiş dosya yenilenir; bağ tablosu (olay → tüketici) bu biçimde |

## Sorgular

- GitHub / web: Obsidian satır içi alan değerinde wikilink ve grafik; türlü bağ ve çıkarılan ters bağ eklentisi; Markdown not tabanında geri bağ ve kopuk bağ bakımı; dosya bağımlılığına göre artımlı yeniden üretim. Yalnız README okundu, kod indirilmedi.

## Seçilen yol

Üç katman, tek kaynak olay günlüğü. (1) Yayılım: `ag.py` içinde bildirimsel bağ tablosu `olay türü → tüketiciler`; her yazma komutundan sonra `ag.yay(ayar)` son imleçten bu yana olayları okur, gereken tüketicileri bir kez çalıştırır (doit ilkesi). Yeni komut olay yazdığı sürece kendiliğinden bağlanır. (2) Bağ: madde alanları wikilink değer taşır (Dataview ilkesi); sorun / karar / ders / fikir notlarında kodun sahip olduğu geri bağ bloğu (Breadcrumbs çıkarılan ters bağ + Foam işaretli blok). (3) Denetim: kopuk, tek yönlü, yetim bağ `dogrula`'da; bayat durum metni kaynağın güncel hâline bakar.

## Neden hazırı değil

Hepsi Obsidian eklentisi ya da ayrı uygulama; yh notlarını kod yazıyor ve stdlib ile kalıyor, eklenti kurmak kişi onayı ister ve motor ondan okuyamaz. Dataview / Breadcrumbs biçimiyle uyumlu yazıldığı için kişi o eklentileri kurarsa ek değer alır, kurmazsa Obsidian'ın yerleşik grafiği yeter.

## Lisans

Kod alınmaz; yalnız yöntem ilhamı. Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-AG

- 1 Sinir ağı: bir iş bitince bütün notlar ve durum dosyaları senkron, notlar çift yönlü bağlı (F-0010)
  - 1a Yayılım: ag.py bağ tablosu (olay → tüketici), ag.yay her yazma komutundan sonra; DEGISTIREN ve yerimi çağrıları tabloya; tüketici hatası uyarı (test)
  - 1b Wikilink alanlar: sorun / karar / bulundu / kaynak değerleri [[…]]; ayrıştırıcı iki biçimi okur; yh yeniden bagla dönüştürür (test)
  - 1c Geri bağ bloğu: sorun, karar, ders, fikir notlarında yh:baglar bloğu, iki yönlü; gövdeye dokunmaz (test)
  - 1d Kapanış zinciri: bitti → sorun, üst, fikir ilerlemesi, kilometre, karar uygulandı, bulundu kaynağı; aynı soru tek cevapla kapanır (test)
  - 1e Bayat durum: kos durum son çıkışı, devir, SIMDI kaynağın güncel hâline bakar (test)
  - 1f Denetim: dogrula kopuk / tek yönlü / yetim bağ; yh ag durum ≤ 1 KB (test)
  - 1g Uçtan uca: örnek kasada zincir, türetilmiş dosyalar güncel, dogrula temiz; bu kasada bagla kuru koşusu kişiye (test_uctan_uca)

## Etki

- Yeni alan MOT-AG (Motor › Sinir ağı).
- `cli.py` (DEGISTIREN kalkar, `ag.yay`), `islem.py` (bitti zinciri), `harita.py` ayrıştırıcı (wikilink değer), `kos.py` (son_cikis), `dogrula.py`, `bilgi.py` (karar notu), `fikir.py` (ilerleme), `yeniden.py` (bagla); `docs/TASARIM.md` §23.2 ve yeni §28.
- MOT-CEK-8 MOT-CEK-3'ün yinelenen sorusu; 1d bu durumu kod düzeyinde önler.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sinir ağı#^mot-ag-1a|MOT-AG-1a]], [[Sinir ağı#^mot-ag-1b|MOT-AG-1b]], [[Sinir ağı#^mot-ag-1c|MOT-AG-1c]], [[Sinir ağı#^mot-ag-1d|MOT-AG-1d]], [[Sinir ağı#^mot-ag-1e|MOT-AG-1e]], [[Sinir ağı#^mot-ag-1f|MOT-AG-1f]], [[Sinir ağı#^mot-ag-1g|MOT-AG-1g]], [[Sinir ağı#^mot-ag-1|MOT-AG-1]]
<!-- /yh:baglar -->
