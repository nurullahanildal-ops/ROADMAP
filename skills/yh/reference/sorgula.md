# sorgula (F-0009, TASARIM §27)

Amaç: yanlış kararı, projeyi yanlış yönlendiren markdown'ı ve eksik soruyu kod yazılmadan bulmak.

| komut | iş | durum |
|---|---|---|
| `yh sorgula tara` | motor taraması, 9 geçiş (A–I), jeton harcamaz; A çelişen karar · B kod↔karar · C CLAUDE.md↔harita · D amaçsız madde · E test edilemez kabul · F yinelenen madde · G bayat bağ · H ters kilometre bağı · I denemesiz riskli karar; en çok 50 bulgu + taşan sayısı | var |
| `yh sorgula yarim` | yarım proje modu (1d): `yh yarim agac --uygula` (2d) yapılmışsa MOT-BAS-10'un 3 sorusu: mimari (10a) · backend (10b) · dosya yapısı (10c); bulgular `mercek: yarim`, kanıtsız düşer; ağaç yoksa çalışmaz |
| `yh sorgula paket [--ajan]` | ≤ 4 KB anlam paketi; `--ajan` ile alt ajan istemi | var |
| `yh sorgula bulgu [--dosya f] [--ikinci f]` | ajan çıktısını süz, kaydet; sıfır bulguda bir kez `YENİDEN BAK` | var |
| `yh sorgula uygula [--cevap "S-xxxxxx=öneri\|koru\|atla\|<metin>"]` | mekanik yama (G: bozuk bağ silinir); anlam bulguları Etki × Belirsizlik puanıyla en çok 5 soru, önerili seçenekle; cevap `kisi` kaynaklı karar olur (`yerine`), düzeltme gerekiyorsa `bulundu::` bağlı madde açılır; cevapsız karar yazılmaz | var |
| `yh sorgula durum` | kayıttaki bulgular, önem başına | var |

- Kayıt: `_durum/sorgu.json`. Önem: KRİTİK, YÜKSEK, ORTA, DÜŞÜK. Her bulgu `dosya:satır` kanıtı taşır; kanıtsız düşer.
- Mercekler: amaç ↔ karar, ön-ölüm, yük taşıyan varsayım. Alt ajan salt okur, yazmaz, soru sormaz.
- Plan mode: inceleme salt okuma; yazım onaydan sonra.
