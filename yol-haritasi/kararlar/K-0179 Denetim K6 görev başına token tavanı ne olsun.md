---
tur: karar
id: K-0179
kapsam: proje
kaynak: kisi
tarih: 2026-11-30
konu: token
---
# K-0179 Denetim K6: görev başına token tavanı ne olsun?

- Soru: Denetim K6: görev başına token tavanı ne olsun?
- Cevap: Şimdilik sayısal eşik YOK; ölçümden sonra belirlenecek (ERTELENDİ). Önce input / cache okuma / cache yazma / çıktı token, model, efor, araç, deneme, süre, sonuç ayrı ölçülür; eski olaylar okunur; A/B benchmark protokolü hazırlanır, pahalı koşu kişi onayı olmadan başlamaz. (kişi onayı 2026-11-30)
- Güncelleme (2026-11-30): ölçümden sonra [[K-0185 Madde başına token tavanı ne olsun|K-0185]] ile eşik belirlendi: madde başına 2,5 M'de uyarır, durdurma yok. Yukarıdaki "sayısal eşik YOK (ERTELENDİ)" artık geçerli değil. (K-0189)

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Verim ve güvence — ölçüm, bağlam yükü, test güvenliği, sağlayıcı sınırı — 2026-11-30 denetimi (ECC + kod kalitesi) sonrası R-01..R-20 test#^mot-vrm-2|MOT-VRM-2]]
<!-- /yh:baglar -->
