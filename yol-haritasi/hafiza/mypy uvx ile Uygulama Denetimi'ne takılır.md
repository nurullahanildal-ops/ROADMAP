# mypy uvx ile Uygulama Denetimi'ne takılır

- Tarih: 2026-11-30

## Belirti
uvx mypy motor: 'Failed to spawn: mypy · Uygulama Denetimi ilkesi bu dosyayı engelledi (os error 4551)'

## Sebep
uvx varsayılan olarak yeni Python (3.14) ile araç ortamı açıyor; bu makinede yeni venv python.exe engelli

## Çözüm
uvx --python 3.12 mypy motor (izinli kurulu Python ile)

## Nasıl yakalanır
mypy adımı spawn hatası verirse önce --python 3.12 dene; ruff etkilenmez
