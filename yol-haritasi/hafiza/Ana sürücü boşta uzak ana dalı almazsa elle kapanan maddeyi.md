# Ana sürücü boşta uzak ana dalı almazsa elle kapanan maddeyi açık sanar

- Tarih: 2026-12-08

## Belirti
[soylendi] Masaüstü gece sürücüsü 'MOT-VRM-21e: 2 deneme kapanmadı' diye 1 saat bekledi; madde başka oturumda kapatılıp origin/main'e itilmişti. ekip oto al laptop dalını birleştirdi ama 'main itilemedi'.

## Sebep
[soylendi] bosta_esitle yalnız uye rolünde çalışıyordu; ana boşta yalnız ekip dallarını alıyor, origin/main'i birleştirmiyordu. Yerel harita eski kaldı, itme reddedildi.

## Çözüm
[soylendi] bosta_esitle ana rolünde de çalışır: main'deyse ve origin/main ileride ise ana_it ile birleştirip iter (ekip_kos._ana_bosta_al). Testi: test_vekil.test_bosta_ana_uzak_ana_dali_alir.

## Nasıl yakalanır
[soylendi] kos durum 'bekliyor' nedeni haritada kapalı bir maddeyi gösteriyor ya da olaylarda 'main itilemedi' varsa: git log HEAD..origin/main boş değil mi bak.
