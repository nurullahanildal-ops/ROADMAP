---
tur: fikir
id: F-0010
durum: yerlesti
kaynak: kisi
tarih: 2026-11-27
boyut: L
dogrulandi: evet
maddeler: mot-ag-1, mot-ag-1a, mot-ag-1b, mot-ag-1c, mot-ag-1d, mot-ag-1e, mot-ag-1f, mot-ag-1g
ilerleme: 8/8
uygulandi: 2026-11-27
---
# F-0010 Sinir ağı: komutlar arası senkron ve notlar arası çift yönlü bağ

## Amaç

Bir iş bittiğinde ilgili bütün md notları ve durum dosyaları kendiliğinden güncellensin; madde, sorun, karar, ders, fikir notları Obsidian grafiğinde çift yönlü bağla birbirine bağlansın

## Kabul

- Tek yayılım noktası: her durum değiştiren komut (kos, hat, kilometre, karar, plan dahil) sonunda olay günlüğünün son imlecinden bu yana yazılan olayları okur ve bağ tablosundaki tüketicileri çalıştırır (görünüm, yer imi, kos durumu, devir, geri bağlar); `cli.DEGISTIREN` ve dağınık `yerimi.guncelle` çağrıları bu tabloya taşınır; tüketici hatası komutu düşürmez, uyarı olur (test).
- Bağ alanları wikilink: `sorun::`, `karar::`, `bulundu::`, `kaynak::` yeni yazımda `[[S-0020 …|S-0020]]` biçiminde; ayrıştırıcı düz ve wikilink biçimini aynı okur; `yh yeniden bagla --uygula` eski alanları dönüştürür, kimlik sayısı değişmez (test).
- Geri bağ: sorun, karar, ders ve fikir notlarında kodun sahip olduğu `<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1a|MOT-AG-1a]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1b|MOT-AG-1b]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1c|MOT-AG-1c]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1d|MOT-AG-1d]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1e|MOT-AG-1e]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1f|MOT-AG-1f]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1g|MOT-AG-1g]], [[Sinir ağı — Bir iş bitince bütün notlar ve durum dosyaları senkron; madde#^mot-ag-1|MOT-AG-1]]
<!-- /yh:baglar -->
