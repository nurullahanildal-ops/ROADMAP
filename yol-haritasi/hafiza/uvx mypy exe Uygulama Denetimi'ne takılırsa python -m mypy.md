# uvx mypy exe Uygulama Denetimi'ne takılırsa python -m mypy

- Tarih: 2026-12-06

## Belirti
[soylendi] uvx --python 3.12 mypy motor: Failed to spawn mypy, Uygulama Denetimi ilkesi bu dosyayı engelledi (os error 4551)

## Sebep
[soylendi] uv araç ortamındaki mypy.exe başlatıcısı imzasız; Windows Uygulama Denetimi engelliyor

## Çözüm
[soylendi] uvx --python 3.12 --from mypy python -m mypy motor (python.exe izinli)

## Nasıl yakalanır
[soylendi] mypy adımı os error 4551 verirse bu yola geç
