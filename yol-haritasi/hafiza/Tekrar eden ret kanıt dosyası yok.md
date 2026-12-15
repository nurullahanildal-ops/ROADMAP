---
etiket: surec
kalip: ret|kanıt dosyası yok
---
# Tekrar eden ret: kanıt dosyası yok

- Tarih: 2026-11-27

## Belirti
[soylendi] 10 kez: kanıt dosyası yok (ilk 2026-11-26, son 2026-11-27). Örnek maddeler: ekl-kur-1e, mot-bas-2h, mot-kos-20a, mot-kos-20c, mot-kos-23a

## Sebep
[soylendi] kanit.DOSYA_RE 'dosya:' yolunu ilk boşlukta keser; boşluklu yol (kilometre / alan notu adları) kısalır, kısa yol bulunamaz

## Çözüm
[soylendi] kanıtta 'dosya:' ile boşluksuz depo-göreli yol ver; boşluklu not için üst klasörü yaz (dosya: yol-haritasi/kilometre), adı düz metinle ekle

