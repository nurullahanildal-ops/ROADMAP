# Masaüstü işi laptopa gitti, masaüstü saatlerce madde almadı

- Tarih: 2026-12-10

## Belirti
[soylendi] Masaüstü gece koşusu saatlerce madde almadı; laptop masaüstü C: envanterini (eko-dsk-6a) üstlendi, EKO-DSK alanı kilitlendi

## Sebep
[soylendi] makine:: ana maddeye elle, tek seferlik yazılmıştı; sonradan eklenen 6a işaretsiz kaldı, laptop ödünç kipte aldı. Ayrıca oto_al yığılı laptop dallarını alfabe sırasıyla tek tek sınadı (dal başına ~15 dk), kırık alt commit hepsini kırdı; bekleyen sürücü motor değişikliğini görmedi

## Çözüm
[soylendi] [kos] makine_alan alan kodunu makineye bağlar (EKO-DSK, EKO-KSF = ana); oto_al önce uç dalı sınar, birleşmiş alt dalları atlar; bekleme döngüsü motor değişince yeniden başlar (aa5e2a88, ce530c62, 003d27fa)

## Nasıl yakalanır
[soylendi] kos_ekip_bekle nedeni 'başka makinede sahipli' ve ekip_oto_al_red aynı testle tekrar ediyorsa; masaüstüne özgü alan makine_alan'da yoksa
