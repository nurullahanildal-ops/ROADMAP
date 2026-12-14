# İki makinede aynı anda devret aynı ders önlem maddelerini aynı kodlarla iki kez açtı

- Tarih: 2026-12-07

## Belirti
[soylendi] Masaüstü ve laptop 00:27'de devret edince ikisi de EKO-KSF-12..15'i ayrı ayrı ekledi; laptop zinciri başka makinede diye bekledi

## Sebep
[soylendi] devret hazırlığı (sorun + ders maddesi) her makinede yerel haritaya yazar; ekip sahipliği hazırlığı kapsamaz, ders kaydı iki klonda da aynı

## Çözüm
[soylendi] Şimdilik satırlar birebir aynı olduğu için birleşim temiz; kalıcı: ekip kipinde hazırlığın ders maddelerini yalnız ana makine açsın, üye origin/main'den alsın

## Nasıl yakalanır
[soylendi] İki makinenin olaylar.jsonl'unda aynı saatte aynı id ile 'ekle' + 'ders_planla'; birleşimde aynı madde kodu iki kez
