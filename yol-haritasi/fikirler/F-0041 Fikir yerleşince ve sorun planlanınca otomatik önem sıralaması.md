---
tur: fikir
id: F-0041
durum: yerlesti
kaynak: kisi
tarih: 2026-12-01
boyut: M
merdiven: 1
dogrulandi: evet
maddeler: mot-kos-61, mot-kos-61a, mot-kos-61b, mot-kos-61c, mot-kos-61d
ilerleme: 5/5
uygulandi: 2026-12-01
---
# F-0041 Fikir yerleşince ve sorun planlanınca otomatik önem sıralaması

## Amaç

Her fikir yerleştirmesinden ve kos başı sorun planından sonra sıra önem sırasına göre kendiliğinden düzenlensin

## Kabul

- Önem sırası (K-0205): sorun çözümü (P0) > kişinin "hemen" dediği fikir > çok iş açan > öteki > en sonda yayın ve son güvenlik
  denetimi. Kişinin elle yazdığı öncelik korunur ve "dokunulmadı" diye listelenir.
- `yh sira duzenle` (yeni alt komut, `yenisira.py` deseni): açık yapraklara önceliği yazar; yeniden çalışınca yazacak şey kalmaz (test).
- Fikrin "hemen" önceliği `yh karar … --konu fikir` cevabından ya da `yh fikir --oncelik hemen`den okunur (test).
- `yh fikir yerlestir` sonunda `sira duzenle` çağrılır; çıktıda "sıra: N madde yeniden düzenlendi" satırı (test).
- Olay günlüğüne `sira_duzenle` kaydı: hangi madde hangi önceliğe geçti.

## Boyut gerekçesi

M: yeni önem anahtarı + yazım komutu + fikir kaynağından öncelik okuma + yerleştirmeye bağlama + olay kaydı ve testler.

## İç tarama

- `motor/yolharitasi/sira.py` `sirala()` anahtarı: son evre, öne alınan, P0/P1, evre sırası, açtığı iş, elle öncelik, son alan,
  not sırası, satır. Yeni maddeler önceliksiz girer, sıraları not ve satır sırasına kalıyor: "önem" yazılmıyor.
- `motor/yolharitasi/yenisira.py`: yarım projede katmanla P0 / P1 / P3 yazar, kişinin önceliğine dokunmaz; aynı desen genelleşir.
- `yh oncelik` tek maddeye öncelik yazar; toplu yeniden düzenleme yok.
- `yh sor benzer "fikir yerleştirince sıra yeniden düzenlensin"`: benzer kayıt yok.

## Dış tarama

Merdiven 1: projedeki `yenisira` deseni genişletilir; dış tarama gerekmez.

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

## Sorgular

- İç: `yh sor benzer "fikir yerleştirince sıra yeniden düzenlensin"`; `sira.sirala` anahtarı ve `yenisira.py` kod okuması

## Seçilen yol

Kendimiz: `yenisira` desenini tüm haritaya genelleyen `sira duzenle`; fikir yerleştirme ve kos hazırlığı onu çağırır.

## Neden hazırı değil

Sıra motoru yh'nin kendi harita biçimine bağlı; hazır yapı yok.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-KOS

- 1 Fikir yerleşince ve sorun planlanınca otomatik önem sıralaması
  - 1a Önem anahtarı ve `yh sira duzenle` (kişinin önceliği korunur, yeniden çalışınca değişiklik yok), test
  - 1b Fikrin "hemen" önceliği: karar cevabından ya da `yh fikir --oncelik`ten okunur, test
  - 1c `yh fikir yerlestir` sonunda `sira duzenle`; çıktıda düzenlenen madde sayısı, test
  - 1d `sira_duzenle` olay kaydı; TASARIM §5 ve fikir.md güncel

## Etki

Yeni fikir eklendiğinde kişi sırayı elle düzeltmek zorunda kalmaz; önemli iş öne, yayın sona kendiliğinden gider.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-61a|MOT-KOS-61a]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-61b|MOT-KOS-61b]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-61c|MOT-KOS-61c]], [[Plan yürütücü 10 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-61|MOT-KOS-61]], [[Plan yürütücü 11 — Planı alt ajan zinciriyle baştan sona yürüt; kişi gerekene kadar durma#^mot-kos-61d|MOT-KOS-61d]]
<!-- /yh:baglar -->
