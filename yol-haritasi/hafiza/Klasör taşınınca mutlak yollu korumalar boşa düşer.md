# Klasör taşınınca mutlak yollu korumalar boşa düşer

- Tarih: 2026-12-11

## Belirti
[soylendi] Depo yeni klasöre taşındı; settings.json deny ve guard.mjs eski mutlak yolu tanıdı, yeni yola yazma engellenmedi

## Sebep
[soylendi] Koruma kuralları sabit mutlak yolla yazılmıştı; taşıma adımı korumaları yeniden yazmadı

## Çözüm
[soylendi] Kurala yeni yolu ekle, eskiyi de tut; selftest'e yeni yola yazma engeli örneği koy; başka depoya yazım kişi onayıyla (vekil yetmez)

## Nasıl yakalanır
[soylendi] Taşımadan sonra korunan depolarda eski kök yolunu grep'le; yeni yola Write denemesi engellenmeli
