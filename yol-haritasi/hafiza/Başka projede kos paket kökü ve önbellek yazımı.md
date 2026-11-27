# Başka projede kos: paket kökü ve önbellek yazımı

- Tarih: 2026-11-27

## Belirti
Alt ajan orkestratör deposunda başlar; kos kaydet her maddeye 'yazma sınırı aşıldı: .yolharitasi/onbellek' TEKRAR verir

## Sebep
Paket --kok taşımıyor (MOT-KOS-25); yazma sınırı motorun kendi önbelleğini ayırmıyor (MOT-KOS-26)

## Çözüm
Düzelene kadar: isteme proje kökü + --kok yaz; onbellek kaynaklı TEKRAR'da madde [x] ve test geçiyorsa yeniden koşma

## Nasıl yakalanır
kos kaydet TEKRAR nedeni yalnız .yolharitasi/onbellek yolları
