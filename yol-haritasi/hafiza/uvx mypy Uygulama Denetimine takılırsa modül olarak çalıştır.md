# uvx mypy Uygulama Denetimine takılırsa modül olarak çalıştır

- Tarih: 2026-12-05

## Belirti
[soylendi] uvx --python 3.12 mypy motor: Failed to spawn, os error 4551

## Sebep
[soylendi] uvx'in ürettiği mypy.exe Uygulama Denetimi'nce engelleniyor

## Çözüm
[soylendi] uvx --python 3.12 --from mypy python -m mypy motor

## Nasıl yakalanır
[soylendi] mypy çağrısı 'Uygulama Denetimi ilkesi bu dosyayı engelledi' ile düşer
