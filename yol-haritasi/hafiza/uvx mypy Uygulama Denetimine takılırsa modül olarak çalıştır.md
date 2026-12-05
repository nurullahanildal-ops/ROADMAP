# uvx mypy Uygulama Denetimine takılırsa modül olarak çalıştır

- Tarih: 2026-12-05

## Belirti
uvx --python 3.12 mypy motor: Failed to spawn, os error 4551

## Sebep
uvx'in ürettiği mypy.exe Uygulama Denetimi'nce engelleniyor

## Çözüm
uvx --python 3.12 --from mypy python -m mypy motor

## Nasıl yakalanır
mypy çağrısı 'Uygulama Denetimi ilkesi bu dosyayı engelledi' ile düşer
