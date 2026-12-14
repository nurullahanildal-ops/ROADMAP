# Koşu ileri commit'i git ihlali sanıp duruyordu

- Tarih: 2026-12-10

## Belirti
[soylendi] Laptop sürücüsü 'DUR git ihlali: işçisi sırasında HEAD hareket etti: commit: yh elle: MOT-KOS-144' ile durdu; madde aslında dalda [x] bitmişti

## Sebep
[soylendi] koruma.ihlal_izi HEAD'in ilerlemesini (işçinin ya da başka oturumun HEAD üstüne attığı commit) reset/checkout ile aynı tuttu; yan_commit yalnız işçi dosyasına dokunmayanı ayırıyordu

## Çözüm
[soylendi] koruma.ileri_commit: reflog'daki yeni girdilerin hepsi commit ve eski HEAD yeni HEAD'in atasıysa ihlal değil (kos_ileri_commit olayı). Gerçek ihlalde de sürekli koşu DUR değil: ihlal_atla maddeyi [!] yapar, sıra sürer (6e42b965)

## Nasıl yakalanır
[soylendi] tests/test_koruma.py ileri commit / amend testleri; olaylarda kos_ileri_commit
