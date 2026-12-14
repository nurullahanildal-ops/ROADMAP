# Kendi haritası devir testi olay günlüğü arşivlenince düşer

- Tarih: 2026-12-05

## Belirti
[soylendi] test_devir.GercekOlaylarTesti.test_kendi_haritasi: IndexError list index out of range ([-1] bitti olayı yok)

## Sebep
[soylendi] olay.py ARSIV_ESIK 1 MB: canlı olaylar.jsonl arşive döner (olay_arsiv/olaylar.00000N.jsonl); test yalnız canlı dosyayı okuyor, yeni dosyada henüz bitti olayı yok. 2026-12-05 21:40 F-0072..F-0081 yerleştirmesi günlüğü eşiğe taşıdı

## Çözüm
[soylendi] ilk yh bitti sonrası kendiliğinden geçer; kök düzeltme: test olay.oku(arsiv=True) ile okusun ya da bitti yoksa skipTest

## Nasıl yakalanır
[soylendi] ls yol-haritasi/_durum/olay_arsiv son dosyanın saati + grep -c bitti canlı günlükte 0
