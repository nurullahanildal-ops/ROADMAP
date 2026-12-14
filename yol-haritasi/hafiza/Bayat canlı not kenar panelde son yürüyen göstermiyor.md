# Bayat canlı not kenar panelde son yürüyen göstermiyor

- Tarih: 2026-12-05

## Belirti
[soylendi] Koşu durunca ya da kos_canli.json bayatlayınca kenar kokpit yalnız 'Koşu çalışmıyor' dedi; hangi işin son yürüdüğü görünmedi

## Sebep
[soylendi] canliDurum CANLI.md başlığını yalnız kod için okuyordu; son yürüyen bilgisi ayrı alan değildi. Önceki deneme commit'i (9fa9f0c2) ana dalın atası değildi, eklenti kısmı kayboldu

## Çözüm
[soylendi] canliDurum canlı değilken sonKod / sonSaat / sonNeden verir; kenarCanli 'Son yürüyen' satırı yazar; canliyken boş

## Nasıl yakalanır
[soylendi] tests/test_kos_canlimd_kapanis.py EklentiBayatNotTesti: bayat dosya, kayıt yok, paralel not, canlı; önceki iz commit'i için git merge-base --is-ancestor <sha> HEAD
