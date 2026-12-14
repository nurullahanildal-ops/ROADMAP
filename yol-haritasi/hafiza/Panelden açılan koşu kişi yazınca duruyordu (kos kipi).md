# Panelden açılan koşu kişi yazınca duruyordu (kos kipi)

- Tarih: 2026-12-08

## Belirti
[soylendi] 3 günde 29 'DUR dur isteği (kişi döndü)'; koşu gece başlatıldı sanılırken herhangi bir sohbete yazınca durdu, iki makinede saatlerce boş kaldı

## Sebep
[soylendi] /yh-kos gece kipine geçmişti ama panel Koşuyu başlat, Ajan başlat ve fikir yürütücü hâlâ --kip kos veriyordu; UserPromptSubmit kancası kos kipindeki sürücüye her istemde dur yazar (22/29 duruş)

## Çözüm
[soylendi] MOT-KOS-131a: üç başlatıcı da --kip gece; bekçi (131b) ölü gece koşusunu ekip dinle turunda diriltir

## Nasıl yakalanır
[soylendi] kos_devret olayında kip=kos varsa ve sonraki kos_sur_bitti 'kişi döndü' ise uyar; yeni başlatıcı eklenince testte --kip gece beklenir
